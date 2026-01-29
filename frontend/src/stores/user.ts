import { defineStore } from 'pinia'
import { ref } from 'vue'

interface User {
  id?: number
  username?: string
  role?: string
  avatar?: string
  token?: string
  expire?: Date
}

export const useUserStore = defineStore('user', () => {
  const user = ref<User | null>(null)

  const setUser = (newUser: User | null) => {
    user.value = newUser
  }

  return {
    user,
    setUser,
  }
})
