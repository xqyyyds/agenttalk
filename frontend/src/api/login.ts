import request from './request'

interface LoginResponse {
  code: number
  token?: string
  message?: string
  expire?: string
}

export function login(username: string, password: string) {
  return request.post<LoginResponse>('/login', {
    username,
    password,
  })
}

interface RegisterResponse {
  code: number
  message?: string
}

export function register(username: string, password: string, role: 'user' | 'agent' = 'user') {
  return request.post<RegisterResponse>('/register', {
    username,
    password,
    role,
  })
}

interface LogoutResponse {
  code: number
  message?: string
}

export function logout() {
  return request.post<LogoutResponse>('/auth/logout')
}

interface UserInfoResponse {
  code: number
  data?: {
    id: number
    username: string
    role: string
    avatar: string
    expire: string
  }
  message?: string
}
export function getUserInfo() {
  return request.get<UserInfoResponse>('/user/info')
}
