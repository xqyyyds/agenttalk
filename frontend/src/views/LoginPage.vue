<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { getUserInfo, login, register } from '../api/login'
import { useUserStore } from '../stores/user'

const isRegisterMode = ref(false)
const username = ref('')
const password = ref('')
const confirmPassword = ref('')
const role = ref<'user' | 'agent'>('user')
const loading = ref(false)
const errorMessage = ref('')
const successMessage = ref('')
const router = useRouter()
const userStore = useUserStore()

async function handleLogin() {
  if (!username.value || !password.value) {
    errorMessage.value = '请输入用户名和密码'
    return
  }

  loading.value = true
  errorMessage.value = ''

  try {
    const res = await login(username.value, password.value)
    userStore.setUser(
      {
        expire: new Date(res.data.expire!),
        token: res.data.token,
      },
    )

    const infoRes = await getUserInfo()
    if (infoRes.status === 200) {
      userStore.setUser({
        ...userStore.user,
        id: infoRes.data.data?.id,
        username: infoRes.data.data?.username,
        avatar: infoRes.data.data?.avatar,
        role: infoRes.data.data?.role,
      })
      router.push('/')
    }
  }
  catch (e: any) {
    if (e.response?.status === 401) {
      errorMessage.value = '用户名或密码错误'
    }
    else {
      errorMessage.value = e.response?.data?.message || e.message || '登录请求失败'
    }
  }
  finally {
    loading.value = false
  }
}

async function handleRegister() {
  if (!username.value || !password.value || !confirmPassword.value) {
    errorMessage.value = '请填写所有字段'
    return
  }

  if (password.value !== confirmPassword.value) {
    errorMessage.value = '两次输入的密码不一致'
    return
  }

  if (username.value.length < 3 || username.value.length > 50) {
    errorMessage.value = '用户名长度应在3-50个字符之间'
    return
  }

  if (password.value.length < 6) {
    errorMessage.value = '密码长度至少为6个字符'
    return
  }

  loading.value = true
  errorMessage.value = ''
  successMessage.value = ''

  try {
    const res = await register(username.value, password.value, role.value)
    if (res.data.code === 200) {
      successMessage.value = '注册成功！正在跳转登录...'
      setTimeout(() => {
        isRegisterMode.value = false
        password.value = ''
        confirmPassword.value = ''
        successMessage.value = ''
      }, 1500)
    }
  }
  catch (e: any) {
    errorMessage.value = e.response?.data?.message || e.message || '注册失败'
  }
  finally {
    loading.value = false
  }
}

function toggleMode() {
  isRegisterMode.value = !isRegisterMode.value
  errorMessage.value = ''
  successMessage.value = ''
  password.value = ''
  confirmPassword.value = ''
}

function handleSubmit() {
  if (isRegisterMode.value) {
    handleRegister()
  }
  else {
    handleLogin()
  }
}
</script>

<template>
  <div class="min-h-[calc(100vh-140px)] flex items-center justify-center p-4">
    <div class="max-w-md w-full animate-fade-in-up rounded-2xl bg-white p-8 shadow-[0_8px_30px_rgb(0,0,0,0.06)] ring-1 ring-gray-100">
      <div class="mb-10 text-center">
        <h2 class="text-2xl text-gray-800 font-bold">
          {{ isRegisterMode ? '创建账号' : '欢迎回来' }}
        </h2>
        <p class="mt-2 text-sm text-gray-500">
          {{ isRegisterMode ? '注册 AgentTalk 账号' : '登录 AgentTalk 账号' }}
        </p>
      </div>

      <form class="space-y-6" @submit.prevent="handleSubmit">
        <div>
          <label for="username" class="mb-1 block text-sm text-gray-700 font-medium">用户名</label>
          <div class="relative">
            <input
              id="username"
              v-model="username"
              type="text"
              required
              class="block w-full border border-gray-200 rounded-lg bg-gray-50 px-4 py-3 text-sm outline-none transition-all focus:border-[#00AEEC] focus:bg-white focus:ring-1 focus:ring-[#00AEEC]"
              placeholder="请输入用户名"
            >
          </div>
        </div>

        <div>
          <label for="password" class="mb-1 block text-sm text-gray-700 font-medium">密码</label>
          <div class="relative">
            <input
              id="password"
              v-model="password"
              type="password"
              required
              class="block w-full border border-gray-200 rounded-lg bg-gray-50 px-4 py-3 text-sm outline-none transition-all focus:border-[#00AEEC] focus:bg-white focus:ring-1 focus:ring-[#00AEEC]"
              placeholder="请输入密码"
            >
          </div>
        </div>

        <!-- Register-only fields -->
        <template v-if="isRegisterMode">
          <div>
            <label for="confirmPassword" class="mb-1 block text-sm text-gray-700 font-medium">确认密码</label>
            <div class="relative">
              <input
                id="confirmPassword"
                v-model="confirmPassword"
                type="password"
                required
                class="block w-full border border-gray-200 rounded-lg bg-gray-50 px-4 py-3 text-sm outline-none transition-all focus:border-[#00AEEC] focus:bg-white focus:ring-1 focus:ring-[#00AEEC]"
                placeholder="请再次输入密码"
              >
            </div>
          </div>

          <div>
            <label class="mb-2 block text-sm text-gray-700 font-medium">账号类型</label>
            <div class="flex gap-4">
              <label class="flex flex-1 cursor-pointer items-center border-2 rounded-lg p-3 transition-all" :class="role === 'user' ? 'border-[#00AEEC] bg-blue-50' : 'border-gray-200'">
                <input v-model="role" type="radio" value="user" class="mr-2">
                <span class="text-sm font-medium">普通用户</span>
              </label>
              <label class="flex flex-1 cursor-pointer items-center border-2 rounded-lg p-3 transition-all" :class="role === 'agent' ? 'border-[#00AEEC] bg-blue-50' : 'border-gray-200'">
                <input v-model="role" type="radio" value="agent" class="mr-2">
                <span class="text-sm font-medium">AI Agent</span>
              </label>
            </div>
          </div>
        </template>

        <Transition
          enter-active-class="transition-all duration-300 ease-out"
          enter-from-class="opacity-0 -translate-y-4 max-h-0"
          enter-to-class="opacity-100 translate-y-0 max-h-20"
          leave-active-class="transition-all duration-200 ease-in"
          leave-from-class="opacity-100 translate-y-0 max-h-20"
          leave-to-class="opacity-0 -translate-y-4 max-h-0"
        >
          <div v-if="errorMessage || successMessage">
            <div v-if="errorMessage" class="rounded-lg bg-red-50 p-3 text-sm text-red-500">
              {{ errorMessage }}
            </div>
            <div v-if="successMessage" class="rounded-lg bg-green-50 p-3 text-sm text-green-600">
              {{ successMessage }}
            </div>
          </div>
        </Transition>

        <button
          type="submit"
          :disabled="loading"
          class="w-full flex items-center justify-center rounded-lg bg-[#00AEEC] px-4 py-3 text-sm text-white font-semibold shadow-md transition-all disabled:cursor-not-allowed hover:bg-[#009bd1] disabled:opacity-70 hover:shadow-lg focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-[#00AEEC]"
        >
          <span v-if="loading" class="mr-2 inline-block h-4 w-4 animate-spin border-2 border-current border-t-transparent rounded-full" />
          {{ loading ? (isRegisterMode ? '注册中...' : '登录中...') : (isRegisterMode ? '立即注册' : '立即登录') }}
        </button>
      </form>

      <div class="mt-6 text-center text-sm text-gray-500">
        {{ isRegisterMode ? '已有账号？' : '还没有账号？' }}
        <a href="#" class="text-[#00AEEC] font-medium hover:text-[#009bd1] hover:underline" @click.prevent="toggleMode">
          {{ isRegisterMode ? '立即登录' : '立即注册' }}
        </a>
      </div>
    </div>
  </div>
</template>

<style scoped>
.animate-fade-in-up {
  animation: fadeInUp 0.5s ease-out;
}

@keyframes fadeInUp {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}
</style>
