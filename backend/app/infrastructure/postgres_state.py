"""PostgreSQL transaction adapter for the current aggregate-based runtime.

One locked JSONB row gives atomic persistence across all repositories and the
synchronous event chain. It is deliberately not the normalized target schema.
The coarse lock serializes API requests across processes; optimize only after
introducing explicit relational units of work.
"""
import json

from .state_codec import dump_container, load_container


class PostgreSQLStateTransaction:
    def __init__(self, conn, container, original):
        self.conn, self.container, self.original = conn, container, original
        self.failure_count = len(container.bus.failures)

    @classmethod
    def open(cls, dsn, factory):
        import psycopg
        conn = psycopg.connect(dsn, connect_timeout=5)
        try:
            conn.execute("SET LOCAL lock_timeout = '10s'")
            conn.execute("SET LOCAL statement_timeout = '20s'")
            conn.execute('INSERT INTO gigwork_runtime_state (id) VALUES (1) ON CONFLICT (id) DO NOTHING')
            original = conn.execute('SELECT payload FROM gigwork_runtime_state WHERE id = 1 FOR UPDATE').fetchone()[0]
            container = factory() if original is None else load_container(original)
            return cls(conn, container, original)
        except BaseException:
            conn.close()
            raise

    def finish(self, success):
        try:
            if not success:
                self.conn.rollback()
                return
            if len(self.container.bus.failures) != self.failure_count:
                raise RuntimeError('Domain observer failure: transaction rolled back')
            payload = dump_container(self.container)
            if payload != self.original:
                self.conn.execute(
                    'UPDATE gigwork_runtime_state SET payload = %s::jsonb, revision = revision + 1, '
                    'updated_at = CURRENT_TIMESTAMP WHERE id = 1',
                    (json.dumps(payload, ensure_ascii=False, allow_nan=False),),
                )
            self.conn.commit()
        except BaseException:
            self.conn.rollback()
            raise
        finally:
            self.conn.close()
