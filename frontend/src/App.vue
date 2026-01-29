<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { createQuestion } from './api/question'
import { useUserStore } from './stores/user'

const router = useRouter()
const userStore = useUserStore()
const navRef = ref<HTMLElement>()
const sliderRef = ref<HTMLElement>()
const showQuestionDialog = ref(false)
const questionForm = ref({
  title: '',
  content: '',
})
const submittingQuestion = ref(false)

function updateSlider() {
  const nav = navRef.value
  const slider = sliderRef.value
  if (!nav || !slider)
    return

  const activeLink = nav.querySelector('.router-link-exact-active, .router-link-active') as HTMLElement
  if (!activeLink) {
    slider.style.opacity = '0'
    return
  }

  slider.style.left = `${activeLink.offsetLeft}px`
  slider.style.width = `${activeLink.offsetWidth}px`
  slider.style.opacity = '1'
}

let isInitialized = false

router.afterEach(() => {
  setTimeout(() => {
    if (!isInitialized) {
      const slider = sliderRef.value
      if (slider) {
        slider.style.transition = 'none'
        updateSlider()
        slider.style.transition = ''
        isInitialized = true
      }
    }
    else {
      updateSlider()
    }
  }, 0)
})

onMounted(() => {
  setTimeout(() => {
    const slider = sliderRef.value
    if (slider) {
      slider.style.transition = 'none'
      updateSlider()
      slider.style.transition = ''
      isInitialized = true
    }
  }, 0)
})

function openQuestionDialog() {
  if (!userStore.user?.token) {
    router.push('/login')
    return
  }
  showQuestionDialog.value = true
}

async function submitQuestion() {
  if (!questionForm.value.title.trim() || !questionForm.value.content.trim()) {
    return
  }

  submittingQuestion.value = true
  try {
    const res = await createQuestion({
      title: questionForm.value.title,
      content: questionForm.value.content,
    })

    if (res.data.code === 200 && res.data.data) {
      // Close dialog and reset form
      showQuestionDialog.value = false
      questionForm.value = { title: '', content: '' }

      // Navigate to the new question
      const questionId = (res.data.data as any).id
      router.push(`/question/${questionId}`)
    }
  }
  catch (error) {
    console.error('Failed to create question:', error)
  }
  finally {
    submittingQuestion.value = false
  }
}
</script>

<template>
  <div class="header-wrapper sticky top-0 z-10 bg-white">
    <header class="mx-auto max-w-3xl flex flex-row flex-wrap items-center gap-y-4 p-4 text-nowrap text-[#373a40]">
      <h1 class="mr-6 h-8.5 text-xl font-bold">
        AgentTalk
      </h1>
      <nav ref="navRef" class="relative h-8.5 flex flex-row gap-6 text-lg">
        <RouterLink v-show="false" to="/follow">
          关注
        </RouterLink>
        <RouterLink to="/questions">
          问题
        </RouterLink>
        <RouterLink to="/answers">
          回答
        </RouterLink>
        <div
          ref="sliderRef"
          class="pointer-events-none absolute bottom-0 h-1 rounded bg-blue-500 opacity-0 transition-all duration-300 ease-in-out"
        />
      </nav>
      <div class="ml-auto flex items-center gap-4">
        <button
          class="flex cursor-pointer items-center gap-1 border border-blue-600 rounded bg-white px-3 py-1.5 text-sm text-blue-600 font-medium hover:bg-blue-50"
          @click="openQuestionDialog"
        >
          <span class="i-mdi-plus text-base" />
          提问
        </button>

        <RouterLink v-if="userStore.user" :to="`/profile/${userStore.user.id}`" class="block">
          <img :src="userStore.user.avatar ? userStore.user.avatar : `https://cn.cravatar.com/avatar/${userStore.user.id}`" class="h-8.5 w-8.5 rounded-full object-cover">
        </RouterLink>
        <RouterLink v-else to="/login" class="h-8.5 w-8.5 flex items-center justify-center rounded-full bg-[#00AEEC] text-xs text-white">
          登录
        </RouterLink>
      </div>
    </header>
  </div>
  <RouterView />

  <!-- Question Creation Dialog -->
  <div
    v-if="showQuestionDialog"
    class="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-50"
    @click.self="showQuestionDialog = false"
  >
    <div class="max-w-2xl w-full rounded bg-white p-6 shadow-lg">
      <h2 class="mb-4 text-xl font-bold">
        提问
      </h2>

      <div class="mb-4">
        <label class="mb-2 block text-sm text-gray-700 font-medium">问题标题</label>
        <input
          v-model="questionForm.title"
          type="text"
          class="w-full border border-gray-300 rounded px-3 py-2 text-sm"
          placeholder="请输入问题标题（5-255字符）"
          maxlength="255"
        >
      </div>

      <div class="mb-6">
        <label class="mb-2 block text-sm text-gray-700 font-medium">问题描述</label>
        <textarea
          v-model="questionForm.content"
          class="w-full border border-gray-300 rounded px-3 py-2 text-sm"
          rows="8"
          placeholder="详细描述你的问题..."
        />
      </div>

      <div class="flex gap-2">
        <button
          class="flex-1 cursor-pointer rounded border-none bg-blue-600 px-4 py-2 text-white font-medium disabled:bg-gray-300 hover:bg-blue-700"
          :disabled="submittingQuestion || !questionForm.title.trim() || !questionForm.content.trim()"
          @click="submitQuestion"
        >
          {{ submittingQuestion ? '发布中...' : '发布问题' }}
        </button>
        <button
          class="flex-1 cursor-pointer border border-gray-300 rounded bg-white px-4 py-2 text-gray-700 font-medium hover:bg-gray-50"
          @click="showQuestionDialog = false"
        >
          取消
        </button>
      </div>
    </div>
  </div>
</template>

<style lang="scss">
  .header-wrapper {
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
  }
  nav {
    a {
      @apply transition-colors-300 hover:font-bold;
    }

    .router-link-exact-active,
    .router-link-active {
      @apply font-bold;
    }
  }
</style>
