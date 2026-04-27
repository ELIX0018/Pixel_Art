import json
import os
from datetime import datetime
from config import Config

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
USERS_FILE = os.path.join(BASE_DIR, 'users.json')
ROOMS_FILE = os.path.join(BASE_DIR, 'rooms.json')

users_db = {}
rooms_db = {}
next_user_id = 1
next_room_id = 1

def load_data():
    global users_db, rooms_db, next_user_id, next_room_id
    
    users_db = {}
    rooms_db = {}
    next_user_id = 1
    next_room_id = 1
    
    if os.path.exists(USERS_FILE):
        try:
            with open(USERS_FILE, 'r', encoding='utf-8') as f:
                content = f.read().strip()
                if content:
                    users_db = json.loads(content)
                if users_db:
                    next_user_id = max(int(uid) for uid in users_db.keys()) + 1
        except (json.JSONDecodeError, ValueError) as e:
            print(f"[Warning] Failed to load users.json: {e}, starting with empty database")
            users_db = {}
    
    if os.path.exists(ROOMS_FILE):
        try:
            with open(ROOMS_FILE, 'r', encoding='utf-8') as f:
                content = f.read().strip()
                if content:
                    loaded_rooms = json.loads(content)
                    rooms_db = {}
                    for room_id, room in loaded_rooms.items():
                        rooms_db[room_id] = room
                        rooms_db[room_id]['players'] = []
                if rooms_db:
                    next_room_id = max(int(rid) for rid in rooms_db.keys()) + 1
        except (json.JSONDecodeError, ValueError) as e:
            print(f"[Warning] Failed to load rooms.json: {e}, starting with empty database")
            rooms_db = {}

def save_data():
    with open(USERS_FILE, 'w', encoding='utf-8') as f:
        json.dump(users_db, f, ensure_ascii=False, indent=2)
    
    rooms_to_save = {}
    for room_id, room in rooms_db.items():
        save_room = room.copy()
        save_room['players'] = []
        rooms_to_save[room_id] = save_room
    with open(ROOMS_FILE, 'w', encoding='utf-8') as f:
        json.dump(rooms_to_save, f, ensure_ascii=False, indent=2)

class User:
    def __init__(self, id, username, password):
        self.id = str(id)
        self.username = username
        self.password = password
        self.created_at = datetime.now().isoformat()
    
    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'created_at': self.created_at
        }
    
    @staticmethod
    def create(username, password):
        global next_user_id
        
        for user in users_db.values():
            if user['username'] == username:
                return None
        
        user = User(next_user_id, username, password)
        users_db[user.id] = {
            'id': user.id,
            'username': user.username,
            'password': user.password,
            'created_at': user.created_at
        }
        next_user_id += 1
        save_data()
        return user
    
    @staticmethod
    def get_by_username(username):
        for user_data in users_db.values():
            if user_data['username'] == username:
                return user_data
        return None
    
    @staticmethod
    def get_by_id(user_id):
        return users_db.get(str(user_id))
    
    @staticmethod
    def verify_password(user_data, password):
        return user_data['password'] == password


class Room:
    def __init__(self, id, name, width, height, pixel_size, creator_id):
        self.id = str(id)
        self.name = name
        self.width = width
        self.height = height
        self.pixelSize = pixel_size
        self.creatorId = creator_id
        self.status = 'waiting'
        self.players = []
        self.pixels = []
        self.created_at = datetime.now().isoformat()
        
        total_pixels = width * height
        for _ in range(total_pixels):
            self.pixels.append({
                'color': Config.DEFAULT_PIXEL_COLOR,
                'shape': Config.DEFAULT_PIXEL_SHAPE
            })
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'width': self.width,
            'height': self.height,
            'pixelSize': self.pixelSize,
            'creatorId': self.creatorId,
            'status': self.status,
            'players': self.players,
            'pixels': self.pixels,
            'created_at': self.created_at
        }
    
    def add_player(self, user_data):
        if len(self.players) >= Config.MAX_PLAYERS_PER_ROOM:
            return False
        
        for player in self.players:
            if player['id'] == user_data['id']:
                return True
        
        self.players.append({
            'id': user_data['id'],
            'username': user_data['username']
        })
        
        if len(self.players) > 0:
            self.status = 'playing'
        
        save_data()
        return True
    
    def remove_player(self, user_id):
        self.players = [p for p in self.players if p['id'] != str(user_id)]
        
        if len(self.players) == 0:
            self.status = 'waiting'
        
        save_data()
        return True
    
    def update_pixel(self, index, color, shape):
        if 0 <= index < len(self.pixels):
            self.pixels[index] = {
                'color': color,
                'shape': shape
            }
            save_data()
            return True
        return False
    
    def update_pixels(self, pixels):
        if len(pixels) == len(self.pixels):
            self.pixels = pixels
            save_data()
            return True
        return False
    
    @staticmethod
    def create(name, width, height, pixel_size, creator_id):
        global next_room_id
        
        if len(rooms_db) >= Config.MAX_ROOMS:
            return None
        
        room = Room(next_room_id, name, width, height, pixel_size, creator_id)
        rooms_db[room.id] = room.to_dict()
        rooms_db[room.id]['players'] = []
        next_room_id += 1
        save_data()
        return room
    
    @staticmethod
    def get_by_id(room_id):
        return rooms_db.get(str(room_id))
    
    @staticmethod
    def get_all():
        return [rooms_db[rid] for rid in rooms_db]
    
    @staticmethod
    def delete(room_id):
        if str(room_id) in rooms_db:
            del rooms_db[str(room_id)]
            save_data()
            return True
        return False


load_data()
