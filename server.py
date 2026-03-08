import json
from aiohttp import web

routes = web.RouteTableDef()

rooms = {}          # room_id -> set(ws)
ws_to_room = {}     # ws -> room_id


@routes.get("/room/{room_id}")
async def room_page(request):
    return web.FileResponse("templates/index.html")


@routes.get("/ws")
async def websocket_handler(request):
    ws = web.WebSocketResponse()
    await ws.prepare(request)

    sid = id(ws)

    async for msg in ws:
        if msg.type == web.WSMsgType.TEXT:
            data = json.loads(msg.data)
            event = data.get("type")

            if event == "join":
                room = data["room"]

                if room not in rooms:
                    rooms[room] = set()

                peers = [id(peer) for peer in rooms[room]]

                await ws.send_json({
                    "type": "existing-peers",
                    "peers": peers
                })

                for peer in rooms[room]:
                    await peer.send_json({
                        "type": "new-peer",
                        "peer_id": sid
                    })

                rooms[room].add(ws)
                ws_to_room[ws] = room

            elif event == "signal":
                target = data["to"]

                for peer in ws_to_room:
                    if id(peer) == target:
                        await peer.send_json(data)
                        break

    # disconnect
    if ws in ws_to_room:
        room = ws_to_room[ws]
        rooms[room].remove(ws)

        for peer in rooms[room]:
            await peer.send_json({
                "type": "peer-left",
                "peer_id": sid
            })

        del ws_to_room[ws]

    return ws


app = web.Application()
app.add_routes(routes)

if __name__ == "__main__":
    web.run_app(app, port=5000)