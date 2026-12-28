"""On Linux a container does not reach what listens on the loopback of its host. This passes one port on, from the inner address of docker (containers and the machine itself
can reach it, nobody in the network) to the loopback. web/start-web.sh starts it: python3 web/relay.py <inner address> <port>"""
import asyncio, contextlib, sys


async def pump(a, b):
    with contextlib.suppress(OSError, asyncio.CancelledError):
        while data := await a.read(65536): b.write(data); await b.drain()
    with contextlib.suppress(OSError): b.close()


async def meet(r, w):
    try: r2, w2 = await asyncio.open_connection('127.0.0.1', port)
    except OSError: w.close(); return
    await asyncio.gather(pump(r, w2), pump(r2, w))


async def main():
    async with await asyncio.start_server(meet, address, port) as server: await server.serve_forever()

address, port = sys.argv[1], int(sys.argv[2])
asyncio.run(main())
