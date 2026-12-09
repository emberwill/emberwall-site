"""Anonymous GET evidence; no cookies/auth/redirects or public mutations."""
import re
import urllib.error
import urllib.parse
import urllib.request
from .core import Hold, digest, stamp
from .transport_b import NoRedirect


def public_probe(config, *, operator=None, allow_live=False, opener=None):
    if operator != 'Will' or not allow_live:
        raise Hold('Will authorizes anonymous read-only probes separately')
    if set(config) != {'url','expected_sha256','expected_marker','purpose','issue_identity'}:
        raise Hold('Explicit URL, expected content identity and probe purpose required')
    u=urllib.parse.urlsplit(config['url'])
    if u.scheme != 'https' or u.username or u.password or u.query or u.fragment or u.port not in (None,443):
        raise Hold('Only anonymous HTTPS URLs without queries are permitted')
    if not ((u.hostname=='emberwall.net' and u.path.startswith('/')) or
            (u.hostname=='zenodo.org' and re.fullmatch('/records/[0-9]+/?',u.path)) or
            (u.hostname=='buttondown.com' and re.fullmatch('/[A-Za-z0-9_-]+/archive/[A-Za-z0-9_-]+/?',u.path))):
        raise Hold('Unapproved public surface URL')
    if config['purpose'] not in ('pages','zenodo','archive-public','archive-gated','archive-hidden'):
        raise Hold('Unrecognized observation purpose')
    if config['purpose'].startswith('archive-') and (u.hostname!='buttondown.com' or not config['issue_identity']):
        raise Hold('Archive observation needs exact preidentified issue, never a generic URL')
    client=opener or urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    try:
        with client.open(urllib.request.Request(config['url'],method='GET'),timeout=120) as response:
            code=response.status;data=response.read(32*1024*1024+1)
    except urllib.error.HTTPError as error:
        code=error.code;data=b'';error.close()
    except (OSError,urllib.error.URLError):
        raise Hold('Anonymous reachability unknown') from None
    if len(data)>32*1024*1024:raise Hold('Public response too large')
    identity=bool(config['expected_sha256'] and digest(data)==config['expected_sha256'] and
                  config['expected_marker'].encode() in data and config['expected_marker'])
    expected=(code==200 and identity) if config['purpose'] in ('pages','zenodo','archive-public') else (
        code in (401,403) if config['purpose']=='archive-gated' else code in (404,410))
    return {'url':config['url'],'method':'GET','http_status':code,'actual_sha256':digest(data),'exact_content_identity':identity,
            'purpose':config['purpose'],'issue_identity':config['issue_identity'],
            'status':('pass' if identity else 'expected_http_policy_unqualified') if expected else 'hold',
            'observed_at':stamp(),'redirects_followed':False,
            'limit':'Gated/hidden status requires account-side policy and exact issue evidence; it does not prove subscriber audience'}
