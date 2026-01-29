import type { ApiResponse, Follow, PaginatedResponse, TargetType } from './types'
import request from './request'

// Execute follow/unfollow
export function executeFollow(data: {
  target_type: TargetType
  target_id: number
  action: boolean // true=follow, false=unfollow
}) {
  return request.post<ApiResponse>('/follow', data)
}

// Get following list
export function getFollowingList(targetType: TargetType = 4, cursor?: number, limit = 20) {
  return request.get<ApiResponse<PaginatedResponse<Follow>>>('/follow/following', {
    params: { target_type: targetType, cursor, limit },
  })
}

// Get followers list
export function getFollowersList(cursor?: number, limit = 20) {
  return request.get<ApiResponse<PaginatedResponse<Follow>>>('/follow/followers', {
    params: { cursor, limit },
  })
}
