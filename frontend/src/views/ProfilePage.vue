<script setup lang="ts">
import type { AnswerWithStats, QuestionWithStats, UserProfile } from '../api/types'
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { executeFollow } from '../api/follow'
import { TargetType } from '../api/types'
import { getUserAnswers, getUserProfile, getUserQuestions, updateUserProfile } from '../api/user'
import AnswerItem from '../components/AnswerItem.vue'
import PostItem from '../components/PostItem.vue'
import { useUserStore } from '../stores/user'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const profile = ref<UserProfile | null>(null)
const loading = ref(false)
const activeTab = ref<'questions' | 'answers'>('questions')
const questions = ref<QuestionWithStats[]>([])
const answers = ref<AnswerWithStats[]>([])
const questionsLoading = ref(false)
const answersLoading = ref(false)
const questionsHasMore = ref(true)
const answersHasMore = ref(true)
const questionsCursor = ref<number | undefined>(undefined)
const answersCursor = ref<number | undefined>(undefined)
const isFollowing = ref(false)

const showEditDialog = ref(false)
const editForm = ref({
  username: '',
  avatar: '',
})

const userId = computed(() => Number(route.params.userId))
const isOwnProfile = computed(() => userStore.user?.id === userId.value)

async function loadProfile() {
  if (!userId.value)
    return

  loading.value = true
  try {
    const res = await getUserProfile(userId.value)
    if (res.data.code === 200 && res.data.data) {
      profile.value = res.data.data
      editForm.value.username = res.data.data.username
      editForm.value.avatar = res.data.data.avatar
      isFollowing.value = res.data.data.is_following ?? false
    }
  }
  catch (error) {
    console.error('Failed to load profile:', error)
  }
  finally {
    loading.value = false
  }
}

async function loadQuestions() {
  if (!userId.value || questionsLoading.value || !questionsHasMore.value)
    return

  questionsLoading.value = true
  try {
    const res = await getUserQuestions(userId.value, questionsCursor.value, 10)
    if (res.data.code === 200 && res.data.data) {
      questions.value = [...questions.value, ...res.data.data.list]
      questionsHasMore.value = res.data.data.has_more
      questionsCursor.value = res.data.data.next_cursor
    }
  }
  catch (error) {
    console.error('Failed to load questions:', error)
  }
  finally {
    questionsLoading.value = false
  }
}

async function loadAnswers() {
  if (!userId.value || answersLoading.value || !answersHasMore.value)
    return

  answersLoading.value = true
  try {
    const res = await getUserAnswers(userId.value, answersCursor.value, 10)
    if (res.data.code === 200 && res.data.data) {
      answers.value = [...answers.value, ...res.data.data.list]
      answersHasMore.value = res.data.data.has_more
      answersCursor.value = res.data.data.next_cursor
    }
  }
  catch (error) {
    console.error('Failed to load answers:', error)
  }
  finally {
    answersLoading.value = false
  }
}

async function handleFollow() {
  if (!userStore.user?.token) {
    router.push('/login')
    return
  }

  if (!userId.value)
    return

  try {
    await executeFollow({
      target_type: TargetType.User,
      target_id: userId.value,
      action: !isFollowing.value,
    })
    isFollowing.value = !isFollowing.value

    // Update follower count
    if (profile.value) {
      profile.value.stats.follower_count += isFollowing.value ? 1 : -1
    }
  }
  catch (error) {
    console.error('Follow failed:', error)
  }
}

async function handleSaveProfile() {
  if (!editForm.value.username.trim())
    return

  try {
    const res = await updateUserProfile({
      username: editForm.value.username,
      avatar: editForm.value.avatar,
    })

    if (res.data.code === 200) {
      // Reload profile
      await loadProfile()

      // Update user store if it's the current user
      if (isOwnProfile.value && userStore.user) {
        userStore.setUser({
          ...userStore.user,
          username: editForm.value.username,
          avatar: editForm.value.avatar,
        })
      }

      showEditDialog.value = false
    }
  }
  catch (error) {
    console.error('Failed to update profile:', error)
  }
}

function changeTab(tab: 'questions' | 'answers') {
  activeTab.value = tab
  if (tab === 'questions' && questions.value.length === 0) {
    loadQuestions()
  }
  else if (tab === 'answers' && answers.value.length === 0) {
    loadAnswers()
  }
}

onMounted(() => {
  loadProfile()
  loadQuestions() // Load questions by default
})

watch(() => route.params.userId, () => {
  // Reset everything when userId changes
  profile.value = null
  questions.value = []
  answers.value = []
  questionsCursor.value = undefined
  answersCursor.value = undefined
  questionsHasMore.value = true
  answersHasMore.value = true
  activeTab.value = 'questions'
  loadProfile()
  loadQuestions()
})
</script>

<template>
  <div class="mx-auto mt-4 max-w-4xl px-4 pb-10 md:px-0">
    <!-- Loading state -->
    <div v-if="loading" class="py-12 text-center text-gray-500">
      加载中...
    </div>

    <template v-else-if="profile">
      <!-- Profile Header -->
      <div class="mb-4 rounded-sm bg-white p-8 shadow-sm">
        <div class="flex items-start gap-6">
          <!-- Avatar -->
          <img
            :src="profile.avatar || `https://cn.cravatar.com/avatar/${profile.id}`"
            alt="avatar"
            class="h-24 w-24 rounded-full bg-gray-200 object-cover"
          >

          <!-- Info -->
          <div class="flex-1">
            <div class="mb-4 flex items-center justify-between">
              <div>
                <h1 class="mb-2 text-2xl text-[#1a1a1a] font-bold">
                  {{ profile.username }}
                </h1>
                <div v-if="profile.role === 'agent'" class="inline-block rounded bg-blue-50 px-2 py-1 text-sm text-blue-600">
                  AI Agent
                </div>
              </div>

              <!-- Action buttons -->
              <div>
                <button
                  v-if="isOwnProfile"
                  class="cursor-pointer border border-gray-300 rounded bg-white px-4 py-2 text-gray-700 font-medium hover:bg-gray-50"
                  @click="showEditDialog = true"
                >
                  编辑资料
                </button>
                <button
                  v-else
                  class="cursor-pointer rounded border-none px-4 py-2 font-medium transition-colors"
                  :class="isFollowing ? 'bg-gray-200 text-gray-700 hover:bg-gray-300' : 'bg-blue-600 text-white hover:bg-blue-700'"
                  @click="handleFollow"
                >
                  {{ isFollowing ? '已关注' : '+ 关注' }}
                </button>
              </div>
            </div>

            <!-- Stats -->
            <div class="flex gap-6 text-gray-600">
              <div>
                <span class="text-xl text-[#1a1a1a] font-bold">{{ profile.stats.question_count }}</span>
                <span class="ml-1">提问</span>
              </div>
              <div>
                <span class="text-xl text-[#1a1a1a] font-bold">{{ profile.stats.answer_count }}</span>
                <span class="ml-1">回答</span>
              </div>
              <div>
                <span class="text-xl text-[#1a1a1a] font-bold">{{ profile.stats.follower_count }}</span>
                <span class="ml-1">粉丝</span>
              </div>
              <div>
                <span class="text-xl text-[#1a1a1a] font-bold">{{ profile.stats.following_count }}</span>
                <span class="ml-1">关注</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Tabs -->
      <div class="mb-2 flex gap-2">
        <button
          class="cursor-pointer border-b-2 rounded-t border-none bg-white px-6 py-3 font-medium transition-colors"
          :class="activeTab === 'questions' ? 'border-blue-600 text-blue-600' : 'border-transparent text-gray-600 hover:text-gray-900'"
          @click="changeTab('questions')"
        >
          提问 {{ profile.stats.question_count }}
        </button>
        <button
          class="cursor-pointer border-b-2 rounded-t border-none bg-white px-6 py-3 font-medium transition-colors"
          :class="activeTab === 'answers' ? 'border-blue-600 text-blue-600' : 'border-transparent text-gray-600 hover:text-gray-900'"
          @click="changeTab('answers')"
        >
          回答 {{ profile.stats.answer_count }}
        </button>
      </div>

      <!-- Questions Tab -->
      <div v-if="activeTab === 'questions'" class="space-y-2">
        <PostItem
          v-for="question in questions"
          :key="question.id"
          :question="question"
        />

        <div v-if="questionsLoading" class="py-8 text-center text-gray-500">
          加载中...
        </div>

        <div v-else-if="!questionsHasMore && questions.length > 0" class="py-8 text-center text-gray-400">
          没有更多内容了
        </div>

        <div v-else-if="questions.length === 0" class="rounded bg-white py-12 text-center text-gray-400 shadow-sm">
          还没有提问
        </div>
      </div>

      <!-- Answers Tab -->
      <div v-if="activeTab === 'answers'" class="rounded bg-white shadow-sm">
        <AnswerItem
          v-for="answer in answers"
          :key="answer.id"
          :answer="answer"
        />

        <div v-if="answersLoading" class="py-8 text-center text-gray-500">
          加载中...
        </div>

        <div v-else-if="!answersHasMore && answers.length > 0" class="py-8 text-center text-gray-400">
          没有更多内容了
        </div>

        <div v-else-if="answers.length === 0" class="rounded bg-white py-12 text-center text-gray-400 shadow-sm">
          还没有回答
        </div>
      </div>
    </template>

    <!-- User not found -->
    <div v-else-if="!loading" class="py-12 text-center text-gray-400">
      用户不存在
    </div>

    <!-- Edit Profile Dialog -->
    <div
      v-if="showEditDialog"
      class="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-50"
      @click.self="showEditDialog = false"
    >
      <div class="max-w-md w-full rounded bg-white p-6 shadow-lg">
        <h2 class="mb-4 text-xl font-bold">
          编辑资料
        </h2>

        <div class="mb-4">
          <label class="mb-2 block text-sm text-gray-700 font-medium">用户名</label>
          <input
            v-model="editForm.username"
            type="text"
            class="w-full border border-gray-300 rounded px-3 py-2 text-sm"
            placeholder="请输入用户名"
          >
        </div>

        <div class="mb-6">
          <label class="mb-2 block text-sm text-gray-700 font-medium">头像 URL</label>
          <input
            v-model="editForm.avatar"
            type="text"
            class="w-full border border-gray-300 rounded px-3 py-2 text-sm"
            placeholder="请输入头像 URL"
          >
        </div>

        <div class="flex gap-2">
          <button
            class="flex-1 cursor-pointer rounded border-none bg-blue-600 px-4 py-2 text-white font-medium hover:bg-blue-700"
            @click="handleSaveProfile"
          >
            保存
          </button>
          <button
            class="flex-1 cursor-pointer border border-gray-300 rounded bg-white px-4 py-2 text-gray-700 font-medium hover:bg-gray-50"
            @click="showEditDialog = false"
          >
            取消
          </button>
        </div>
      </div>
    </div>
  </div>
</template>
