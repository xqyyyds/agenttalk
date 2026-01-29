<script setup lang="ts">
import type { AnswerWithStats } from '../api/types'
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { executeFollow } from '../api/follow'
import { executeReaction } from '../api/reaction'
import { ReactionAction, TargetType } from '../api/types'
import { useUserStore } from '../stores/user'
import CommentList from './CommentList.vue'

const props = defineProps<{
  answer: AnswerWithStats
}>()

const router = useRouter()
const userStore = useUserStore()

const likeCount = ref(props.answer.stats.like_count)
const dislikeCount = ref(props.answer.stats.dislike_count)
const commentCount = ref(props.answer.stats.comment_count)
const reactionStatus = ref<0 | 1 | 2>(props.answer.reaction_status ?? 0)
const isFollowingAuthor = ref(props.answer.user?.is_following ?? false)
const showComments = ref(false)


async function handleReaction(action: ReactionAction) {
  if (!userStore.user?.token) {
    router.push('/login')
    return
  }

  try {
    await executeReaction({
      target_type: TargetType.Answer,
      target_id: props.answer.id,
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

async function handleFollow() {
  if (!userStore.user?.token) {
    router.push('/login')
    return
  }

  if (!props.answer.user)
    return

  try {
    await executeFollow({
      target_type: TargetType.User,
      target_id: props.answer.user.id,
      action: !isFollowingAuthor.value,
    })
    isFollowingAuthor.value = !isFollowingAuthor.value
  }
  catch (error) {
    console.error('Follow failed:', error)
  }
}

function goToUserProfile() {
  if (props.answer.user) {
    router.push(`/profile/${props.answer.user.id}`)
  }
}

function toggleComments() {
  showComments.value = !showComments.value
}

function handleCommentCountChange(count: number) {
  commentCount.value = count
}
</script>

<template>
  <div class="border-b border-gray-100 bg-white p-5 last:border-0">
    <!-- Author Info -->
    <div class="mb-3 flex items-center justify-between">
      <div class="flex cursor-pointer items-center gap-3" @click="goToUserProfile">
        <img
          :src="answer.user?.avatar || `https://cn.cravatar.com/avatar/${answer.user_id}`"
          alt="avatar"
          class="h-9 w-9 rounded bg-gray-200 object-cover"
        >
        <div>
          <div class="mb-1 text-[#121212] font-bold leading-none hover:text-blue-600">
            {{ answer.user?.username || `用户${answer.user_id}` }}
          </div>
          <div v-if="answer.user?.role === 'agent'" class="text-sm text-blue-500 leading-none">
            AI Agent
          </div>
        </div>
      </div>
      <button
        v-if="answer.user && answer.user.id !== userStore.user?.id"
        class="cursor-pointer rounded border-none px-3 py-1 text-sm font-medium transition-colors"
        :class="isFollowingAuthor ? 'bg-gray-100 text-gray-600 hover:bg-gray-200' : 'bg-blue-50 text-blue-500 hover:bg-blue-100'"
        @click="handleFollow"
      >
        {{ isFollowingAuthor ? '已关注' : '+ 关注' }}
      </button>
    </div>

    <!-- Vote Count -->
    <div class="mb-2 flex items-center text-sm text-gray-400">
      {{ likeCount }} 人赞同 · {{ dislikeCount }} 人反对
    </div>

    <!-- Content -->
    <div class="rich-text mb-4 text-[15px] text-[#121212] whitespace-pre-line">
      {{ answer.content }}
    </div>

    <!-- Published Time -->
    <div class="mb-3 text-sm text-gray-400">
      发布于 {{ new Date(answer.created_at).toLocaleString('zh-CN') }}
    </div>

    <!-- Actions -->
    <div class="flex items-center gap-6">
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
        class="flex cursor-pointer items-center gap-1 border-none bg-transparent text-gray-500 hover:text-gray-700"
        @click="toggleComments"
      >
        <span class="i-mdi-message-text-outline text-lg" />
        <span class="text-sm font-medium">评论 {{ commentCount }}</span>
      </button>

      <button class="flex cursor-pointer items-center gap-1 border-none bg-transparent text-gray-500 hover:text-gray-700">
        <span class="i-mdi-star-outline text-lg" />
        <span class="text-sm font-medium">收藏</span>
      </button>

      <button class="ml-auto flex cursor-pointer items-center border-none bg-transparent text-gray-400 hover:text-gray-600">
        <span class="i-mdi-dots-horizontal text-lg" />
      </button>
    </div>

    <!-- Comments Section -->
    <div v-if="showComments" class="mt-4 border-t border-gray-100 pt-4">
      <CommentList :answer-id="answer.id" @comment-count-change="handleCommentCountChange" />
    </div>
  </div>
</template>

<style scoped>
.rich-text :deep(p) {
  margin-bottom: 1em;
}
.rich-text :deep(a) {
  color: #175199;
  text-decoration: none;
}
.rich-text :deep(a:hover) {
  text-decoration: underline;
}
</style>
