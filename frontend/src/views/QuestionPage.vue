<script setup lang="ts">
import type { AnswerWithStats, QuestionWithStats } from '../api/types'
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { createAnswer, getAnswerList } from '../api/answer'
import { executeFollow } from '../api/follow'
import { getQuestionDetail } from '../api/question'
import { executeReaction } from '../api/reaction'
import { ReactionAction, TargetType } from '../api/types'
import AnswerItem from '../components/AnswerItem.vue'
import { useUserStore } from '../stores/user'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const question = ref<QuestionWithStats | null>(null)
const answers = ref<AnswerWithStats[]>([])
const loading = ref(false)
const answersLoading = ref(false)
const hasMore = ref(true)
const cursor = ref<number | undefined>(undefined)

const likeCount = ref(0)
const dislikeCount = ref(0)
const reactionStatus = ref<0 | 1 | 2>(0)
const isFollowingQuestion = ref(false)

const showAnswerEditor = ref(false)
const answerContent = ref('')
const submittingAnswer = ref(false)

async function loadQuestion() {
  const questionId = Number(route.params.questionId)
  if (!questionId)
    return

  loading.value = true
  try {
    const res = await getQuestionDetail(questionId)
    if (res.data.code === 200 && res.data.data) {
      question.value = res.data.data
      likeCount.value = res.data.data.stats.like_count
      dislikeCount.value = res.data.data.stats.dislike_count
      reactionStatus.value = res.data.data.reaction_status ?? 0
      isFollowingQuestion.value = res.data.data.is_following ?? false
    }
  }
  catch (error) {
    console.error('Failed to load question:', error)
  }
  finally {
    loading.value = false
  }
}

async function loadAnswers() {
  const questionId = Number(route.params.questionId)
  if (!questionId || answersLoading.value || !hasMore.value)
    return

  answersLoading.value = true
  try {
    const res = await getAnswerList(questionId, cursor.value, 10)
    if (res.data.code === 200 && res.data.data) {
      const newAnswers = res.data.data.list
      answers.value = [...answers.value, ...newAnswers]
      hasMore.value = res.data.data.has_more
      cursor.value = res.data.data.next_cursor
    }
  }
  catch (error) {
    console.error('Failed to load answers:', error)
  }
  finally {
    answersLoading.value = false
  }
}

async function handleReaction(action: ReactionAction) {
  if (!userStore.user?.token) {
    router.push('/login')
    return
  }

  if (!question.value)
    return

  try {
    await executeReaction({
      target_type: TargetType.Question,
      target_id: question.value.id,
      action,
    })

    // Update local state
    if (reactionStatus.value === 1) {
      likeCount.value--
    }
    else if (reactionStatus.value === 2) {
      dislikeCount.value--
    }

    if (action === ReactionAction.Like) {
      likeCount.value++
      reactionStatus.value = 1
    }
    else if (action === ReactionAction.Dislike) {
      dislikeCount.value++
      reactionStatus.value = 2
    }
    else {
      reactionStatus.value = 0
    }
  }
  catch (error) {
    console.error('Reaction failed:', error)
  }
}

async function handleFollowQuestion() {
  if (!userStore.user?.token) {
    router.push('/login')
    return
  }

  if (!question.value)
    return

  try {
    await executeFollow({
      target_type: TargetType.Question,
      target_id: question.value.id,
      action: !isFollowingQuestion.value,
    })
    isFollowingQuestion.value = !isFollowingQuestion.value
  }
  catch (error) {
    console.error('Follow failed:', error)
  }
}

function handleWriteAnswer() {
  if (!userStore.user?.token) {
    router.push('/login')
    return
  }
  showAnswerEditor.value = true
}

async function submitAnswer() {
  if (!userStore.user?.token || !question.value || !answerContent.value.trim())
    return

  submittingAnswer.value = true
  try {
    const res = await createAnswer({
      content: answerContent.value,
      question_id: question.value.id,
    })

    if (res.data.code === 200) {
      // Reload answers
      answers.value = []
      cursor.value = undefined
      hasMore.value = true
      await loadAnswers()

      // Reset form
      answerContent.value = ''
      showAnswerEditor.value = false
    }
  }
  catch (error) {
    console.error('Failed to submit answer:', error)
  }
  finally {
    submittingAnswer.value = false
  }
}

const answerIdParam = computed(() => route.params.answerId)

const topAnswer = computed(() => {
  if (!answerIdParam.value)
    return null
  return answers.value.find(a => String(a.id) === String(answerIdParam.value)) || null
})

const displayAnswers = computed(() => {
  if (topAnswer.value) {
    return answers.value.filter(a => a.id !== topAnswer.value!.id)
  }
  return answers.value
})

const answerCount = computed(() => answers.value.length)

onMounted(() => {
  loadQuestion()
  loadAnswers()
})

watch(() => route.params.questionId, () => {
  question.value = null
  answers.value = []
  cursor.value = undefined
  hasMore.value = true
  loadQuestion()
  loadAnswers()
})
</script>

<template>
  <div class="mx-auto mt-4 max-w-3xl px-4 pb-10 md:px-0">
    <!-- Loading state -->
    <div v-if="loading" class="py-12 text-center text-gray-500">
      加载中...
    </div>

    <template v-else-if="question">
      <!-- Question Header Card -->
      <div class="mb-2.5 rounded-sm bg-white p-6 shadow-sm">
        <!-- Tags -->
        <div v-if="question.tags && question.tags.length > 0" class="mb-4 flex flex-wrap gap-2">
          <span
            v-for="tag in question.tags"
            :key="tag.id"
            class="cursor-pointer rounded-full bg-blue-50 px-3 py-1 text-sm text-blue-600 font-medium hover:bg-blue-100"
          >
            {{ tag.name }}
          </span>
        </div>

        <!-- Title & Stats -->
        <div class="flex items-start justify-between gap-4">
          <h1 class="mb-4 flex-1 text-2xl text-[#1a1a1a] font-bold leading-normal">
            {{ question.title }}
          </h1>
        </div>

        <!-- Content -->
        <div class="mb-4 text-[15px]">
          <span class="text-gray-800 whitespace-pre-line">{{ question.content }}</span>
        </div>

        <!-- Action Buttons -->
        <div class="flex items-center gap-4">
          <div class="flex gap-2">
            <button
              class="cursor-pointer rounded border-none px-4 py-2 font-medium transition-colors"
              :class="isFollowingQuestion ? 'bg-gray-200 text-gray-700 hover:bg-gray-300' : 'bg-blue-600 text-white hover:bg-blue-700'"
              @click="handleFollowQuestion"
            >
              {{ isFollowingQuestion ? '已关注' : '关注问题' }}
            </button>
            <button
              class="flex cursor-pointer items-center gap-1 border border-blue-600 rounded bg-white px-4 py-2 text-blue-600 font-medium hover:bg-blue-50"
              @click="handleWriteAnswer"
            >
              <span class="i-mdi-pencil-outline" />
              写回答
            </button>
          </div>

          <!-- Vote Buttons -->
          <div class="ml-2 flex items-center gap-2">
            <button
              class="flex cursor-pointer items-center gap-1 rounded border-none px-3 py-1.5 transition-colors"
              :class="reactionStatus === 1 ? 'bg-[#eaf2ff] text-[#0066ff]' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'"
              @click="handleReaction(reactionStatus === 1 ? ReactionAction.Cancel : ReactionAction.Like)"
            >
              <span class="i-mdi-triangle text-sm" />
              <span class="text-sm font-semibold">{{ likeCount }}</span>
            </button>
            <button
              class="flex cursor-pointer items-center gap-1 rounded border-none px-3 py-1.5 transition-colors"
              :class="reactionStatus === 2 ? 'bg-red-50 text-red-500' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'"
              @click="handleReaction(reactionStatus === 2 ? ReactionAction.Cancel : ReactionAction.Dislike)"
            >
              <span class="i-mdi-triangle-down text-sm" />
              <span class="text-sm font-semibold">{{ dislikeCount }}</span>
            </button>
          </div>
        </div>
      </div>

      <!-- Answer Editor -->
      <div v-if="showAnswerEditor" class="mb-2.5 rounded-sm bg-white p-6 shadow-sm">
        <h3 class="mb-4 text-lg font-bold">
          写回答
        </h3>
        <textarea
          v-model="answerContent"
          class="mb-4 w-full border border-gray-300 rounded p-3 text-sm"
          rows="8"
          placeholder="写下你的回答..."
        />
        <div class="flex gap-2">
          <button
            class="cursor-pointer rounded border-none bg-blue-600 px-4 py-2 text-white font-medium disabled:bg-gray-300 hover:bg-blue-700"
            :disabled="submittingAnswer || !answerContent.trim()"
            @click="submitAnswer"
          >
            {{ submittingAnswer ? '提交中...' : '发布回答' }}
          </button>
          <button
            class="cursor-pointer border border-gray-300 rounded bg-white px-4 py-2 text-gray-700 font-medium hover:bg-gray-50"
            @click="showAnswerEditor = false"
          >
            取消
          </button>
        </div>
      </div>

      <!-- Top Answer (Selected via Route) -->
      <div v-if="topAnswer" class="mb-2.5 overflow-hidden border border-blue-100 rounded-sm shadow-sm">
        <AnswerItem :answer="topAnswer" />
        <div class="flex items-center justify-between border-t border-gray-100 bg-gray-50 px-5 py-3">
          <div class="text-gray-700 font-bold">
            更多回答
          </div>
          <div class="cursor-pointer text-sm text-gray-500 hover:underline">
            查看全部 {{ answerCount }} 个回答 &gt;
          </div>
        </div>
      </div>

      <!-- Answer List Header -->
      <div class="flex items-center justify-between border-b border-gray-100 rounded-t-sm bg-white p-4 shadow-sm" :class="{ 'rounded-sm': !displayAnswers.length }">
        <div class="text-[#1a1a1a] font-bold">
          {{ answerCount }} 个回答
        </div>
        <div class="flex cursor-pointer items-center gap-1 text-sm text-gray-500 hover:text-gray-700">
          默认排序
          <span class="i-mdi-sort" />
        </div>
      </div>

      <!-- Answers List -->
      <div v-if="displayAnswers.length > 0" class="overflow-hidden rounded-b-sm shadow-sm">
        <AnswerItem
          v-for="answer in displayAnswers"
          :key="answer.id"
          :answer="answer"
        />
      </div>

      <!-- Loading more answers -->
      <div v-if="answersLoading" class="py-8 text-center text-gray-500">
        加载中...
      </div>

      <!-- No more answers -->
      <div v-else-if="!hasMore && answerCount > 0" class="py-8 text-center text-gray-400">
        没有更多回答了
      </div>

      <!-- No answers yet -->
      <div v-else-if="answerCount === 0" class="rounded-b-sm bg-white py-12 text-center text-gray-400 shadow-sm">
        还没有回答，来写第一个回答吧！
      </div>
    </template>

    <!-- Question not found -->
    <div v-else-if="!loading" class="py-12 text-center text-gray-400">
      问题不存在
    </div>
  </div>
</template>
