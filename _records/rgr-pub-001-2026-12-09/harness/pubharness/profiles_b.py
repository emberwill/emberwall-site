"""Check observed bounds, then load Will's complete hash-bound adopted r2 profile."""
from .core import Hold, digest
from .profiles import inventory, adopted_profiles


def confirmed_inventory():
    value = inventory()
    bounds = {'New this week':(33,99), 'Updated':(28,84), 'Earlier notes':(5,15), 'Next':(3,11), 'sign_off':(1,1)}
    for name, (low,high) in bounds.items():
        p = value['profiles']['email:' + name]
        if (p['min'],p['max']) != (low,high):
            raise Hold('Recounted profile differs from Will-confirmed bounds; do not silently adopt')
    value['profiles'] = adopted_profiles()
    value.update(kind='ADOPTED_R2_PROFILES_NOT_FREEZE', profile_sha256=digest(value['profiles']),
                 identity_mappings='Will confirmed all four titles at 15:33; narrow suitability remains open',
                 unconfirmed=[k for k,p in value['profiles'].items() if p['status'] in ('missing','proposed')])
    return value
