<template>
  <div class="room-list-container">
    <header class="header">
      <h1>像素艺术创作</h1>
      <div class="user-info">
        <span>欢迎, {{ user?.username }}</span>
        <button @click="logout" class="logout-btn">退出登录</button>
      </div>
    </header>

    <main class="main-content">
      <div class="actions">
        <button @click="createRoom" class="create-btn">创建房间</button>
        <button @click="refreshRooms" class="refresh-btn">刷新</button>
      </div>

      <div class="rooms-grid">
        <div 
          v-for="room in rooms" 
          :key="room.id" 
          class="room-card"
          @click="joinRoom(room.id)"
        >
          <h3>{{ room.name }}</h3>
          <p>尺寸: {{ room.width }} x {{ room.height }}</p>
          <p>色块大小: {{ room.pixelSize }}px</p>
          <p>人数: {{ room.players.length }} / 5</p>
          <div class="status" :class="room.status">
            {{ room.status === 'waiting' ? '等待中' : '进行中' }}
          </div>
        </div>

        <div v-if="rooms.length === 0" class="empty-state">
          <p>暂无房间，点击创建房间开始创作吧！</p>
        </div>
      </div>
    </main>
  </div>
</template>

<script>
import axios from 'axios'

export default {
  name: 'RoomList',
  data() {
    return {
      user: null,
      rooms: []
    }
  },
  async mounted() {
    this.user = JSON.parse(localStorage.getItem('user'))
    await this.loadRooms()
  },
  methods: {
    async loadRooms() {
      try {
        const response = await axios.get('/api/rooms')
        this.rooms = response.data
      } catch (err) {
        console.error('加载房间失败:', err)
      }
    },
    async refreshRooms() {
      await this.loadRooms()
    },
    createRoom() {
      this.$router.push('/create-room')
    },
    async joinRoom(roomId) {
      try {
        const response = await axios.post(`/api/rooms/${roomId}/join`, {
          userId: this.user.id
        })
        if (response.data.success) {
          this.$router.push(`/room/${roomId}`)
        }
      } catch (err) {
        alert(err.response?.data?.message || '加入房间失败')
      }
    },
    logout() {
      localStorage.removeItem('user')
      this.$router.push('/')
    }
  }
}
</script>

<style scoped>
.room-list-container {
  min-height: 100vh;
  background: #f5f5f5;
}

.header {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  padding: 20px 40px;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header h1 {
  margin: 0;
  font-size: 24px;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 15px;
}

.logout-btn {
  background: rgba(255, 255, 255, 0.2);
  color: white;
  border: 1px solid rgba(255, 255, 255, 0.3);
  padding: 8px 16px;
  border-radius: 6px;
  cursor: pointer;
  transition: background 0.3s;
}

.logout-btn:hover {
  background: rgba(255, 255, 255, 0.3);
}

.main-content {
  padding: 30px 40px;
}

.actions {
  display: flex;
  gap: 15px;
  margin-bottom: 30px;
}

.create-btn, .refresh-btn {
  padding: 12px 24px;
  border: none;
  border-radius: 8px;
  font-size: 16px;
  cursor: pointer;
  transition: transform 0.2s, box-shadow 0.2s;
}

.create-btn {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.refresh-btn {
  background: #fff;
  color: #333;
  border: 2px solid #e0e0e0;
}

.create-btn:hover, .refresh-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 5px 20px rgba(0, 0, 0, 0.1);
}

.rooms-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 20px;
}

.room-card {
  background: white;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
  cursor: pointer;
  transition: transform 0.2s, box-shadow 0.2s;
}

.room-card:hover {
  transform: translateY(-5px);
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.15);
}

.room-card h3 {
  margin: 0 0 15px 0;
  color: #333;
  font-size: 18px;
}

.room-card p {
  margin: 8px 0;
  color: #666;
  font-size: 14px;
}

.status {
  display: inline-block;
  margin-top: 10px;
  padding: 4px 12px;
  border-radius: 20px;
  font-size: 12px;
  font-weight: 500;
}

.status.waiting {
  background: #e8f5e9;
  color: #2e7d32;
}

.status.playing {
  background: #e3f2fd;
  color: #1565c0;
}

.empty-state {
  grid-column: 1 / -1;
  text-align: center;
  padding: 60px;
  color: #666;
}

.empty-state p {
  font-size: 16px;
}
</style>
