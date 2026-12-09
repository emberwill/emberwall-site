"""Prospective B09 binding checks. No credentials, network or release methods."""
from copy import deepcopy
from datetime import timedelta
import sys
from urllib.parse import urlsplit, unquote
from .core import Hold, halifax, instant
from .v03_schema import schemas as historical_schemas

SCHEMA_VIEW = 'RGR-PUB-001/standing-schema/K-cap60-B09/1'

def schemas_k():
    """Only the adopted K cap differs from the historical strict schemas."""
    value=deepcopy(historical_schemas())
    caps=[value[name]['properties']['standing']['properties']['thresholds']['properties']['spend_cap_cad']
          for name in ('standing-grant-v03','bundle-v03')]
    if any(cap!={'type':'integer','const':25} for cap in caps):raise Hold('Unexpected parent cap schema')
    for cap in caps:cap['const']=60
    return value

def activate_schema_view():
    """Explicit offline/Part3 bootstrap; grants still require actual ratification."""
    from .runtime_k import activate
    profile=activate()
    for name,module in tuple(sys.modules.items()):
        if name.startswith('pubharness.') and module is not None and name!=__name__:
            if getattr(module,'schemas',None) is historical_schemas:module.schemas=schemas_k
    return {**profile,'schema_view':SCHEMA_VIEW,'grant_activation':False}

def email_sections_for_occurrence(update_inventory, brief_next_line):
    if not isinstance(update_inventory,list) or any(not isinstance(x,dict) or not x.get('work_id') for x in update_inventory):
        raise Hold('Explicit update inventory required')
    if brief_next_line is not None and (not isinstance(brief_next_line,str) or not brief_next_line.strip()):
        raise Hold('Next authority must be the actual weekly brief line')
    required=['New this week','sign_off'];allowed=required+['Earlier notes']
    if update_inventory:allowed.append('Updated')
    if brief_next_line is not None:allowed.append('Next')
    return {'required_email_sections':required,'allowed_email_sections':allowed}

def validate_email_section_authority(text, update_inventory, brief_next_line):
    from .profiles import email_sections,email_marker_failures
    policy=email_sections_for_occurrence(update_inventory,brief_next_line)
    sections=email_sections(text)
    if email_marker_failures(text) or not set(policy['required_email_sections']).issubset(sections) or set(sections)-set(policy['allowed_email_sections']):
        raise Hold('A16 recurring sections differ from authorized occurrence facts')
    if 'Next' in sections and sections['Next'].splitlines()[0]!=brief_next_line:
        raise Hold('Next must match its exact weekly brief line')
    return policy

def buttondown_inventory(pages, username='Willember'):
    """Validate a completed, ordered GET inventory without retaining addresses."""
    if username!='Willember' or not pages:raise Hold('Bound newsletter inventory required')
    expected='https://api.buttondown.com/v1/emails';seen=set();count=0
    for page in pages:
        if not isinstance(page,dict) or page.get('request_url')!=expected or expected in seen or page.get('http_status')!=200:
            raise Hold('Incomplete, repeated or forbidden newsletter inventory')
        seen.add(expected)
        if not isinstance(page.get('results'),list):raise Hold('Invalid email inventory page')
        for email in page['results']:
            url=email.get('absolute_url') if isinstance(email,dict) else None
            if not isinstance(url,str):raise Hold('Email absolute_url missing')
            try:u=urlsplit(url);port=u.port
            except ValueError:raise Hold('Malformed email absolute_url') from None
            segments=u.path.split('/')
            if (u.scheme!='https' or u.hostname!='buttondown.com' or u.username or u.password or port not in (None,443)
                or u.query or u.fragment or len(segments)<3 or segments[1]!=username
                or any(unquote(x) in ('.','..') or unquote(x)!=x for x in segments)):
                raise Hold('Email URL is outside the bound newsletter')
            count+=1
        nxt=page.get('next')
        if nxt is not None:
            if not isinstance(nxt,str):raise Hold('Invalid pagination URL')
            try:u=urlsplit(nxt);port=u.port
            except ValueError:raise Hold('Invalid pagination URL') from None
            if u.scheme!='https' or u.netloc!='api.buttondown.com' or u.path!='/v1/emails' or not u.query or u.fragment or port not in (None,443):
                raise Hold('Unbound pagination target')
        expected=nxt
    if expected is not None or count==0:raise Hold('Inventory incomplete or identity unproved by empty results')
    return {'username':username,'emails_checked':count,'pages_checked':len(pages),'complete':True,'status':'pass'}

def require_fresh_probe(observed_at, launch_at):
    age=(instant(launch_at)-instant(observed_at)).total_seconds()
    if not 0<=age<=900:raise Hold('Probe must be refreshed within 15 minutes before launch/release')
    return age

def require_clock(observed_at, launch_at, skew_seconds):
    age=(instant(launch_at)-instant(observed_at)).total_seconds()
    if not 0<=age<=3600 or not isinstance(skew_seconds,(int,float)) or abs(skew_seconds)>60:
        raise Hold('Clock evidence exceeds adopted age/skew')

def launch_window(start_at, work_starts_at, operator_present, check_interval_seconds=300):
    if not start_at or not work_starts_at:raise Hold('Will fills exact launch and work-start instants at launch')
    start=halifax(instant(start_at));end=halifax(instant(work_starts_at))
    if (str(start.date())!='2026-12-11' or str(end.date())!='2026-12-11' or start.hour>=12
        or end<=start or not operator_present or check_interval_seconds!=300):
        raise Hold('Friday morning supervised pre-work window required')
    noon=start.replace(hour=12,minute=0,second=0,microsecond=0)
    end=min(end,noon)
    if end<=start:raise Hold('No authorized pre-work morning window remains')
    return {'start':start.isoformat(),'end':end.isoformat(),'timezone':'America/Halifax',
            'planned_minutes':105,'recommended_available_minutes':120,
            'planning_fit':(end-start)>=timedelta(minutes=120),'escalation_seconds':3600}

def require_activation(grant, config):
    """This draft may qualify structurally but cannot authorize execution."""
    freeze=config.get('freeze_commit')
    if not isinstance(freeze,str) or len(freeze)!=40 or any(c not in '0123456789abcdef' for c in freeze):
        raise Hold('Part2 exact freeze commit is still required')
    if freeze not in grant['standing']['required_freeze_commits']:
        raise Hold('Final grant must bind actual freeze ancestry')
    if not config.get('external_timestamp_evidence_sha256') or grant.get('ratification',{}).get('principal')!='Will':
        raise Hold('Part3 timestamp/read-back/exact-hash ratification required')
    raise Hold('B09 preparation is not a production activation entry point')
