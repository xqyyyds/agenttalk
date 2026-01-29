import axios from 'axios'
import { useToast } from 'vue-toastification'
import router from '../router'
import { useUserStore } from '../stores/user'

const toast = useToast()

const service = axios.create({
  baseURL: '/api',
  timeout: 5000,
})

service.interceptors.request.use(
  (config) => {
    const userStore = useUserStore()
    const token = userStore.user?.token
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  },
)

service.interceptors.response.use(
  (response) => {
    return response
  },
  (error) => {
    if (error.response) {
      const status = error.response.status
      const message = error.response.data?.message || '请求失败'

      if (status === 401) {
        toast.error('未授权，请重新登录')
        router.push('/login')
      }
      else if (status === 403) {
        toast.error('没有权限访问')
      }
      else if (status === 404) {
        toast.error('请求的资源不存在')
      }
      else if (status === 500) {
        toast.error('服务器错误，请稍后重试')
      }
      else {
        toast.error(message)
      }
    }
    else if (error.code === 'ECONNABORTED') {
      toast.error('请求超时，请检查网络连接')
    }
    else {
      toast.error('网络错误，请检查网络连接')
    }

    return Promise.reject(error)
  },
)

export default service
