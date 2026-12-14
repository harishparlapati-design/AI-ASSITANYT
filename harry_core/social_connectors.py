"""Provider catalog and policy for read-only social learning connectors.

This module deliberately describes official API endpoints and minimum read scopes.
OAuth client registration, consent, callback handling and encrypted token storage
are separate deployment prerequisites and are not simulated here.
"""
PROVIDERS = {
    "youtube": {
        "label": "YouTube",
        "hosts": ("youtube.googleapis.com", "www.googleapis.com"),
        "oauth_authorize": "https://accounts.google.com/o/oauth2/v2/auth",
        "oauth_token": "https://oauth2.googleapis.com/token",
        "scopes": ("https://www.googleapis.com/auth/youtube.readonly",),
        "read_endpoint_example": "https://youtube.googleapis.com/youtube/v3/channels?part=snippet&mine=true",
        "limitations": "Public metadata may use an API key; account-owned/private channel data requires Google OAuth consent. API quota and Google app verification may apply.",
        "account_access": "Google account with a YouTube channel",
    },
    "instagram": {
        "label": "Instagram",
        "hosts": ("graph.facebook.com",),
        "oauth_authorize": "https://www.facebook.com/vXX.X/dialog/oauth",
        "oauth_token": "https://graph.facebook.com/vXX.X/oauth/access_token",
        "scopes": ("instagram_basic", "pages_show_list", "pages_read_engagement"),
        "read_endpoint_example": "https://graph.facebook.com/vXX.X/me/accounts",
        "limitations": "Instagram Graph API access is for eligible Professional (Business/Creator) accounts, commonly linked to a Facebook Page. Consumer personal accounts are not supported by this API. Meta app review/permissions may apply.",
        "account_access": "Instagram Professional account linked to a Facebook Page",
    },
    "reddit": {
        "label": "Reddit",
        "hosts": ("oauth.reddit.com",),
        "oauth_authorize": "https://www.reddit.com/api/v1/authorize",
        "oauth_token": "https://www.reddit.com/api/v1/access_token",
        "scopes": ("identity", "read"),
        "read_endpoint_example": "https://oauth.reddit.com/api/v1/me",
        "limitations": "OAuth application registration, user consent, rate limits and Reddit API access rules apply. Use the approved API; no scraping or automated account actions.",
        "account_access": "Reddit account authorizing Harry",
    },
    "x": {
        "label": "X",
        "hosts": ("api.x.com", "api.twitter.com"),
        "oauth_authorize": "https://twitter.com/i/oauth2/authorize",
        "oauth_token": "https://api.x.com/2/oauth2/token",
        "scopes": ("users.read", "tweet.read", "offline.access"),
        "read_endpoint_example": "https://api.x.com/2/users/me",
        "limitations": "X API product access, project/app credentials, plan entitlements and rate limits apply. Read scopes only; write scopes are intentionally excluded.",
        "account_access": "X account authorizing Harry",
    },
    "linkedin": {
        "label": "LinkedIn",
        "hosts": ("api.linkedin.com",),
        "oauth_authorize": "https://www.linkedin.com/oauth/v2/authorization",
        "oauth_token": "https://www.linkedin.com/oauth/v2/accessToken",
        "scopes": ("openid", "profile"),
        "read_endpoint_example": "https://api.linkedin.com/v2/userinfo",
        "limitations": "Available products and permissions depend on LinkedIn app approval. Member and organization content APIs may require additional approved products/scopes; no broad-feed access is assumed.",
        "account_access": "LinkedIn member authorizing Harry",
    },
}

def list_providers():
    return [{"id": key, **value} for key, value in PROVIDERS.items()]

def validate_endpoint(provider, url):
    import urllib.parse
    item = PROVIDERS.get(str(provider or "").lower())
    if not item:
        raise ValueError("unsupported social provider")
    parsed = urllib.parse.urlparse(str(url or ""))
    if parsed.scheme != "https" or (parsed.hostname or "").lower() not in item["hosts"]:
        raise ValueError("endpoint host is not approved for this social provider")
    if parsed.username or parsed.password:
        raise ValueError("credentials must not be embedded in endpoint URLs")
    if any(__import__("re").search(r"(?i)(token|key|secret|password|auth)", key)
           for key, _value in urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)):
        raise ValueError("credentials must not be embedded in endpoint query strings")
    return parsed
