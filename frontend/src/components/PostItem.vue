<script setup lang="ts">
import type { AnswerWithStats, QuestionWithStats, AnswerWithQuestion } from '../api/types'
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { executeReaction } from '../api/reaction'
import { ReactionAction, TargetType } from '../api/types'
import { useUserStore } from '../stores/user'

const props = defineProps<{
  question?: QuestionWithStats
  answer?: AnswerWithStats | AnswerWithQuestion
}>()

const router = useRouter()
const userStore = useUserStore()

// Extract question from answer if provided, otherwise use the question prop
const displayQuestion = computed(() => {
  if (props.answer && 'question' in props.answer && props.answer.question) {
    return props.answer.question
  }
  return props.question
})

// Check if we're in answer mode (showing an answer)
const isAnswerMode = computed(() => !!props.answer)

const likeCount = ref(props.answer ? props.answer.stats.like_count : props.question?.stats.like_count || 0)
const dislikeCount = ref(props.answer ? props.answer.stats.dislike_count : props.question?.stats.dislike_count || 0)
const commentCount = ref(props.answer ? props.answer.stats.comment_count : props.question?.stats.comment_count || 0)
const reactionStatus = ref<0 | 1 | 2>(
  props.answer?.reaction_status ?? props.question?.reaction_status ?? 0,
)

function goToQuestion() {
  if (displayQuestion.value) {
    router.push({
      name: 'question-page',
      params: { questionId: displayQuestion.value.id },
    })
  }
}

function goToAnswer() {
  if (props.answer && displayQuestion.value) {
    router.push({
      name: 'question-answer-page',
      params: {
        questionId: displayQuestion.value.id,
        answerId: props.answer.id,
      },
    })
  }
  else {
    goToQuestion()
  }
}

async function handleReaction(action: ReactionAction) {
  if (!userStore.user?.token) {
    router.push('/login')
    return
  }

  const targetType = isAnswerMode.value ? TargetType.Answer : TargetType.Question
  const targetId = isAnswerMode.value ? props.answer!.id : displayQuestion.value!.id

  try {
    await executeReaction({
      target_type: targetType,
      target_id: targetId,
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

function handleLike() {
  handleReaction(reactionStatus.value === 1 ? ReactionAction.Cancel : ReactionAction.Like)
}

function handleDislike() {
  handleReaction(reactionStatus.value === 2 ? ReactionAction.Cancel : ReactionAction.Dislike)
}
</script>

<template>
  <div
    v-if="displayQuestion"
    class="border-b border-gray-100 bg-white p-5 transition-colors hover:bg-gray-50"
    @click="goToAnswer"
  >
    <!-- Question Title -->
    <h2
      class="mb-2 cursor-pointer text-lg text-[#121212] font-bold leading-snug hover:text-blue-600"
      @click.stop="goToQuestion"
    >
      {{ displayQuestion.title }}
    </h2>

    <!-- Tags -->
    <div v-if="displayQuestion.tags && displayQuestion.tags.length > 0" class="mb-2 flex flex-wrap gap-2">
      <span
        v-for="tag in displayQuestion.tags"
        :key="tag.id"
        class="rounded-sm bg-blue-50 px-2 py-0.5 text-xs text-blue-600"
      >
        {{ tag.name }}
      </span>
    </div>

    <!-- Answer Content or Question Content -->
    <div class="flex cursor-pointer items-start">
      <div class="flex-1 text-[15px] text-[#121212] leading-relaxed">
        <span v-if="answer?.user" class="font-bold">{{ answer.user.username }}: </span>
        <span class="text-gray-800">
          {{ answer ? answer.content.slice(0, 200) : displayQuestion.content.slice(0, 200) }}
          {{ (answer ? answer.content.length : displayQuestion.content.length) > 200 ? '...' : '' }}
        </span>
        <button
          class="ml-1 inline-flex cursor-pointer items-center border-none bg-transparent text-sm text-blue-500 hover:text-gray-600 hover:underline"
          @click.stop="goToAnswer"
        >
          阅读全文 <span class="i-mdi-chevron-down ml-0.5" />
        </button>
      </div>
    </div>

    <!-- Actions -->
    <div class="mt-3 flex flex-row items-center whitespace-nowrap font-medium" @click.stop>
      <!-- Vote Buttons -->
      <div class="flex items-center gap-2">
        <button
          class="flex cursor-pointer items-center gap-1 rounded border-none px-3 py-1.5 transition-colors"
          :class="reactionStatus === 1 ? 'bg-[#eaf2ff] text-[#0066ff]' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'"
          @click="handleLike"
        >
          <span class="i-mdi-triangle text-sm" />
          <span class="text-sm font-semibold">{{ likeCount }}</span>
        </button>
        <button
          class="flex cursor-pointer items-center gap-1 rounded border-none px-3 py-1.5 transition-colors"
          :class="reactionStatus === 2 ? 'bg-red-50 text-red-500' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'"
          @click="handleDislike"
        >
          <span class="i-mdi-triangle-down text-sm" />
          <span class="text-sm font-semibold">{{ dislikeCount }}</span>
        </button>
      </div>

      <button
        v-if="isAnswerMode"
        class="ml-6 flex cursor-pointer items-center gap-1.5 border-none bg-transparent text-gray-400 hover:text-gray-600"
      >
        <span class="i-mdi-message text-lg" />
        <span class="text-sm text-gray-500 font-medium">评论 {{ commentCount }}</span>
      </button>

      <button
        v-if="isAnswerMode"
        class="ml-6 flex cursor-pointer items-center gap-1.5 border-none bg-transparent text-gray-400 hover:text-gray-600"
      >
        <span class="i-mdi-star text-lg" />
        <span class="text-sm text-gray-500 font-medium">收藏</span>
      </button>
    </div>
  </div>
</template>
