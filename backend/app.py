from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_socketio import SocketIO, emit, join_room, leave_room
from config import Config
from models import User, Room, save_data
import json

app = Flask(__name__)
app.config.from_object(Config)
CORS(app, resources={r"/api/*": {"origins": "*"}})
socketio = SocketIO(app, cors_allowed_origins="*", async_mode=Config.SOCKETIO_ASYNC_MODE)

@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return jsonify({'message': '用户名和密码不能为空'}), 400
    
    user = User.create(username, password)
    if not user:
        return jsonify({'message': '用户名已存在'}), 400
    
    return jsonify({
        'message': '注册成功',
        'user': user.to_dict()
    }), 201

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return jsonify({'message': '用户名和密码不能为空'}), 400
    
    user_data = User.get_by_username(username)
    if not user_data:
        return jsonify({'message': '用户不存在'}), 404
    
    if not User.verify_password(user_data, password):
        return jsonify({'message': '密码错误'}), 401
    
    return jsonify({
        'message': '登录成功',
        'user': {
            'id': user_data['id'],
            'username': user_data['username']
        }
    }), 200

@app.route('/api/rooms', methods=['GET'])
def get_rooms():
    rooms = Room.get_all()
    rooms_list = []
    for room in rooms:
        rooms_list.append({
            'id': room['id'],
            'name': room['name'],
            'width': room['width'],
            'height': room['height'],
            'pixelSize': room['pixelSize'],
            'creatorId': room['creatorId'],
            'status': room['status'],
            'players': room.get('players', [])
        })
    return jsonify(rooms_list), 200

@app.route('/api/rooms', methods=['POST'])
def create_room():
    data = request.get_json()
    name = data.get('name', '未命名房间')
    width = data.get('width', 32)
    height = data.get('height', 32)
    pixel_size = data.get('pixelSize', 16)
    creator_id = data.get('creatorId')
    
    if not creator_id:
        return jsonify({'message': '需要用户ID'}), 400
    
    width = max(4, min(128, width))
    height = max(4, min(128, height))
    pixel_size = max(8, min(32, pixel_size))
    
    user_data = User.get_by_id(creator_id)
    if not user_data:
        return jsonify({'message': '用户不存在'}), 404
    
    room = Room.create(name, width, height, pixel_size, creator_id)
    if not room:
        return jsonify({'message': '房间数量已达上限'}), 503
    
    room_dict = room.to_dict()
    socketio.emit('room_created', {
        'id': room_dict['id'],
        'name': room_dict['name'],
        'width': room_dict['width'],
        'height': room_dict['height'],
        'pixelSize': room_dict['pixelSize'],
        'status': 'waiting',
        'players': []
    })
    
    return jsonify({
        'message': '房间创建成功',
        'room': room_dict
    }), 201

@app.route('/api/rooms/<room_id>', methods=['GET'])
def get_room(room_id):
    room = Room.get_by_id(room_id)
    if not room:
        return jsonify({'message': '房间不存在'}), 404
    
    return jsonify(room), 200

@app.route('/api/rooms/<room_id>/join', methods=['POST'])
def join_room_api(room_id):
    data = request.get_json()
    user_id = data.get('userId')
    
    if not user_id:
        return jsonify({'message': '需要用户ID'}), 400
    
    room = Room.get_by_id(room_id)
    if not room:
        return jsonify({'message': '房间不存在'}), 404
    
    user_data = User.get_by_id(user_id)
    if not user_data:
        return jsonify({'message': '用户不存在'}), 404
    
    players = room.get('players', [])
    
    if len(players) >= Config.MAX_PLAYERS_PER_ROOM:
        return jsonify({'message': '房间已满'}), 403
    
    for player in players:
        if player['id'] == str(user_id):
            return jsonify({
                'success': True,
                'message': '已在房间中'
            }), 200
    
    player_info = {'id': str(user_data['id']), 'username': user_data['username']}
    players.append(player_info)
    room['players'] = players
    room['status'] = 'playing'
    
    save_data()
    
    socketio.emit('user_joined', {
        'roomId': room_id,
        'player': player_info
    }, room=room_id)
    
    return jsonify({
        'success': True,
        'message': '加入房间成功'
    }), 200

@app.route('/api/rooms/<room_id>/leave', methods=['POST'])
def leave_room_api(room_id):
    data = request.get_json()
    user_id = data.get('userId')
    
    if not user_id:
        return jsonify({'message': '需要用户ID'}), 400
    
    room = Room.get_by_id(room_id)
    if not room:
        return jsonify({'message': '房间不存在'}), 404
    
    players = room.get('players', [])
    room['players'] = [p for p in players if p['id'] != str(user_id)]
    
    if len(room['players']) == 0:
        room['status'] = 'waiting'
    
    save_data()
    
    socketio.emit('user_left', {
        'roomId': room_id,
        'userId': str(user_id)
    }, room=room_id)
    
    return jsonify({
        'success': True,
        'message': '离开房间成功'
    }), 200

@app.route('/api/rooms/<room_id>/sync', methods=['PUT'])
def sync_room(room_id):
    data = request.get_json()
    pixels = data.get('pixels')
    
    if pixels is None:
        return jsonify({'message': '需要像素数据'}), 400
    
    room = Room.get_by_id(room_id)
    if not room:
        return jsonify({'message': '房间不存在'}), 404
    
    current_pixels = room.get('pixels', [])
    if len(pixels) == len(current_pixels):
        room['pixels'] = pixels
        save_data()
        
        socketio.emit('sync', {
            'roomId': room_id,
            'pixels': pixels
        }, room=room_id)
        
        return jsonify({
            'success': True,
            'message': '同步成功'
        }), 200
    
    return jsonify({'message': '同步失败'}), 400

@socketio.on('connect')
def handle_connect():
    print('Client connected:', request.sid)

@socketio.on('join')
def on_join(data):
    room_id = data.get('roomId')
    user_id = data.get('userId')
    
    if room_id and user_id:
        join_room(room_id)
        print(f'User {user_id} joined room {room_id}')
        
        room = Room.get_by_id(room_id)
        if room:
            emit('sync', {
                'pixels': room.get('pixels', []),
                'players': room.get('players', [])
            }, room=request.sid)

@socketio.on('leave')
def on_leave(data):
    room_id = data.get('roomId')
    user_id = data.get('userId')
    
    if room_id and user_id:
        leave_room(room_id)
        print(f'User {user_id} left room {room_id}')

@socketio.on('pixel_update')
def on_pixel_update(data):
    room_id = data.get('roomId')
    pixel_index = data.get('pixelIndex')
    pixel = data.get('pixel')
    
    if room_id is not None and pixel_index is not None and pixel:
        room = Room.get_by_id(room_id)
        if room:
            pixels = room.get('pixels', [])
            if 0 <= pixel_index < len(pixels):
                pixels[pixel_index] = {
                    'color': pixel['color'],
                    'shape': pixel['shape']
                }
                room['pixels'] = pixels
                save_data()
                
                emit('pixel_update', {
                    'pixelIndex': pixel_index,
                    'pixel': pixel
                }, room=room_id, skip_sid=request.sid)

@socketio.on('disconnect')
def handle_disconnect():
    print('Client disconnected:', request.sid)

if __name__ == '__main__':
    print('Starting Pixel Art Server...')
    print(f'HTTP server on http://localhost:5000')
    print(f'WebSocket server on ws://localhost:5000')
    socketio.run(app, host='0.0.0.0', port=5000, debug=True)
