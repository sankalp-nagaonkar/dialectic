"""Reject foreign browser origins on both HTTP and Socket.IO transports."""
from starlette.datastructures import Headers
from starlette.responses import PlainTextResponse


class LoopbackOnly:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope['type'] in ('http', 'websocket'):
            headers = Headers(scope=scope)
            host = headers.get('host')
            origin = headers.get('origin')
            if (host not in ('127.0.0.1:8765', 'localhost:8765')
                    or (origin is not None and origin != 'http://' + host)
                    or headers.get('sec-fetch-site') == 'cross-site' and scope['path'] != '/'):
                if scope['type'] == 'websocket':
                    return await send({'type': 'websocket.close', 'code': 1008})
                return await PlainTextResponse('Local requests only', status_code=403)(scope, receive, send)
        await self.app(scope, receive, send)
