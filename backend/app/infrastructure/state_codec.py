"""Versioned JSON representation of the runtime aggregate; never uses pickle.

Repository objects are mutable and may be changed without calling add(). Persist
all aggregate state at the transaction boundary, including nested values and
State pattern status, rather than attempting to intercept repository writes.
"""
from dataclasses import fields, is_dataclass
from datetime import date, datetime, time
from decimal import Decimal
from enum import Enum

from ..domain import entities, enums, events, geo
from ..domain.pricing import PayRuleConfig

REPOSITORIES = (
    'users', 'workers', 'businesses', 'documents', 'shifts', 'assignments',
    'earnings', 'payments', 'offers', 'ratings', 'notifications', 'complaints',
)
# Allow only application-owned domain classes, never import names from data.
_TYPES = {
    cls.__name__: cls
    for module in (entities, events, geo, enums)
    for cls in vars(module).values()
    if isinstance(cls, type) and cls.__module__ == module.__name__
    and (is_dataclass(cls) or issubclass(cls, Enum))
}
_TYPES['PayRuleConfig'] = PayRuleConfig


def encode(value):
    if isinstance(value, Enum):
        return {'$enum': type(value).__name__, 'value': value.value}
    if isinstance(value, (datetime, date, time, Decimal)):
        return {'$scalar': type(value).__name__, 'value': str(value)}
    if is_dataclass(value) and not isinstance(value, type):
        name = type(value).__name__
        if _TYPES.get(name) is not type(value):
            raise TypeError(f'Unsupported domain type: {name}')
        data = {f.name: encode(getattr(value, f.name)) for f in fields(value) if f.name != '_state'}
        if isinstance(value, (entities.Shift, entities.Assignment)):
            data['_status'] = encode(value.status)
        return {'$type': name, 'fields': data}
    if isinstance(value, (set, frozenset, tuple)):
        items = value if isinstance(value, tuple) else sorted(value, key=str)
        return {'$collection': type(value).__name__, 'items': [encode(x) for x in items]}
    if isinstance(value, list):
        return [encode(x) for x in value]
    if isinstance(value, dict):
        return {'$map': [[encode(k), encode(v)] for k, v in value.items()]}
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    raise TypeError(f'Unsupported value: {type(value).__name__}')


def decode(value):
    if isinstance(value, list):
        return [decode(x) for x in value]
    if not isinstance(value, dict):
        return value
    if '$enum' in value:
        cls = _TYPES[value['$enum']]
        if not issubclass(cls, Enum):
            raise ValueError('Invalid enum')
        return cls(value['value'])
    if '$scalar' in value:
        parsers = {'datetime': datetime.fromisoformat, 'date': date.fromisoformat,
                   'time': time.fromisoformat, 'Decimal': Decimal}
        return parsers[value['$scalar']](value['value'])
    if '$collection' in value:
        return {'set': set, 'frozenset': frozenset, 'tuple': tuple}[value['$collection']](
            decode(x) for x in value['items'])
    if '$map' in value:
        return {decode(k): decode(v) for k, v in value['$map']}
    if '$type' in value:
        cls = _TYPES[value['$type']]
        if not is_dataclass(cls):
            raise ValueError('Invalid domain type')
        kwargs = {k: decode(v) for k, v in value['fields'].items()}
        status = kwargs.pop('_status', None)
        obj = cls(**kwargs)
        if isinstance(obj, (entities.Shift, entities.Assignment)):
            obj.restore_state(status)
        return obj
    raise ValueError('Unknown snapshot encoding')


def dump_container(c):
    return {'format': 1,
            'repositories': {name: [encode(obj) for obj in getattr(c.store, name)] for name in REPOSITORIES},
            'event_log': encode(c.bus.log), 'event_failures': encode(c.bus.failures),
            'clock': encode(c.clock._fixed), 'pay_rules': encode(c.calculator.cfg)}


def load_container(data):
    from ..container import build_container
    if data['format'] != 1 or set(data['repositories']) != set(REPOSITORIES):
        raise ValueError('Unsupported GigWork snapshot format')
    c = build_container(now=decode(data['clock']), pay_rules=decode(data['pay_rules']))
    for name in REPOSITORIES:
        for item in data['repositories'][name]:
            getattr(c.store, name).add(decode(item))
    # Restore audit history without replaying observers or duplicating payments.
    c.bus.log[:] = decode(data['event_log'])
    c.bus.failures[:] = decode(data['event_failures'])
    return c
