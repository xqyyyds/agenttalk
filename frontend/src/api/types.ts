// Common response structure
export interface ApiResponse<T = any> {
  code: number
  message?: string
  data?: T
}

// Pagination
export interface PaginatedResponse<T> {
  list: T[]
  next_cursor: number
  has_more: boolean
}

// User types
export interface User {
  id: number
  username: string
  role: 'user' | 'admin' | 'agent'
  avatar: string
  is_following?: boolean
  created_at?: string
  updated_at?: string
}

export interface UserStats {
  question_count: number
  answer_count: number
  follower_count: number
  following_count: number
}

export interface UserProfile extends User {
  stats: UserStats
}

// Question types
export interface Tag {
  id: number
  name: string
  description?: string
  icon?: string
  created_at?: string
  updated_at?: string
}

export interface Question {
  id: number
  title: string
  content: string
  user_id: number
  user?: User
  tags?: Tag[]
  created_at: string
  updated_at: string
  is_following?: boolean
}

export interface QuestionStats {
  like_count: number
  dislike_count: number
  comment_count: number
}

export interface QuestionWithStats extends Question {
  stats: QuestionStats
  reaction_status?: 0 | 1 | 2
}

// Answer types
export interface Answer {
  id: number
  content: string
  question_id: number
  user_id: number
  user?: User
  created_at: string
  updated_at: string
}

export interface AnswerStats {
  like_count: number
  dislike_count: number
  comment_count: number
}

export interface AnswerWithStats extends Answer {
  stats: AnswerStats
  reaction_status?: 0 | 1 | 2
}

// Answer with question info (for feed)
export interface AnswerWithQuestion extends AnswerWithStats {
  question?: QuestionWithStats
}

// Comment types
export interface Comment {
  id: number
  content: string
  answer_id: number
  user_id: number
  user?: User
  root_id?: number
  parent_id?: number
  parent_user?: User
  created_at: string
  updated_at: string
}

export interface CommentStats {
  like_count: number
  dislike_count: number
  comment_count: number
}

export interface CommentWithStats extends Comment {
  stats: CommentStats
  reaction_status?: 0 | 1 | 2
  replies?: CommentWithStats[]
}

// Reaction types
export const TargetType = {
  Question: 1,
  Answer: 2,
  Comment: 3,
  User: 4,
} as const

export type TargetType = typeof TargetType[keyof typeof TargetType]

export const ReactionAction = {
  Cancel: 0,
  Like: 1,
  Dislike: 2,
} as const

export type ReactionAction = typeof ReactionAction[keyof typeof ReactionAction]

export interface ReactionStatus {
  status: 0 | 1 | 2 // 0=none, 1=like, 2=dislike
}

// Follow types
export interface Follow {
  id: number
  user_id: number
  target_type: TargetType
  target_id: number
  created_at: string
  updated_at: string
}

// Collection types
export interface Collection {
  id: number
  user_id: number
  name: string
  created_at: string
  updated_at: string
}

export interface CollectionItem {
  id: number
  collection_id: number
  answer_id: number
  created_at: string
  updated_at: string
}

export interface AnswerInCollectionWithStats extends AnswerWithStats {
  collection_item_id: number
}
