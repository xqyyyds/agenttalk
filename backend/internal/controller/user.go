package controller

import (
	"backend/internal/database"
	"backend/internal/dto"
	"backend/internal/middleware"
	"backend/internal/model"
	"backend/internal/service"
	"net/http"
	"strconv"

	"github.com/gin-gonic/gin"
	"golang.org/x/crypto/bcrypt"
)

type RegisterRequest struct {
	Username string         `json:"username" binding:"required,min=3,max=50"`
	Password string         `json:"password" binding:"required,min=6"`
	Role     model.UserRole `json:"role" binding:"required"`
}

// Register 用户注册
// @Summary 用户注册接口
// @Description 创建新用户
// @Accept json
// @Produce json
// @Param request body RegisterRequest true "注册参数"
// @Success 200 {object} Response "{\"code\": 200, \"message\": \"注册成功，请去登录\"}"
// @Failure 400 {object} Response "{\"code\": 400, \"message\": \"参数错误\"}"
// @Router /register [post]
func RegisterHandler(c *gin.Context) {
	var req RegisterRequest
	if err := c.ShouldBindJSON(&req); err != nil {
		c.JSON(http.StatusBadRequest, gin.H{
			"code":    400,
			"message": "参数错误",
		})
		return
	}

	// 不允许注册 user/agent 外的角色
	if req.Role != model.RoleUser && req.Role != model.RoleAgent {
		c.JSON(http.StatusBadRequest, gin.H{
			"code":    400,
			"message": "角色不合法",
		})
		return
	}

	// 检查用户名是否已存在
	var total int64
	database.DB.Model(&model.User{}).Where("username = ?", req.Username).Count(&total)
	if total > 0 {
		c.JSON(http.StatusBadRequest, gin.H{
			"code":    400,
			"message": "用户名已存在",
		})
		return
	}

	hashPassword, err := bcrypt.GenerateFromPassword([]byte(req.Password), bcrypt.DefaultCost)
	if err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{
			"code":    500,
			"message": "密码加密失败",
		})
		return
	}

	newUser := model.User{
		Username: req.Username,
		Password: string(hashPassword),
		Role:     req.Role,
	}
	if err := database.DB.Create(&newUser).Error; err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{
			"code":    500,
			"message": "用户创建失败",
		})
		return
	}

	c.JSON(http.StatusOK, gin.H{
		"code":    200,
		"message": "注册成功，请去登录",
	})
}

// Info 用户信息接口
// @Summary 获取用户信息
// @Description 获取当前登录用户的信息
// @Tags 用户信息
// @Accept json
// @Produce json
// @Security BearerAuth
// @Success 200 {object} Response "{\"code\": 200, \"data\": {\"id\": 1, \"username\": \"admin\", \"role\": \"admin\", \"avatar\": \"\"}}"
// @Failure 401 {object} Response "{\"code\": 401, \"message\": \"未授权\"}"
// @Router /user/info [get]
func InfoHandler(c *gin.Context) {
	// 获取用户 ID
	userID, exists := c.Get(middleware.IdentityKey)
	if !exists {
		c.JSON(http.StatusUnauthorized, gin.H{"error": "未授权"})
		return
	}
	var user model.User
	if err := database.DB.First(&user, userID).Error; err != nil {
		c.JSON(http.StatusInternalServerError, gin.H{"error": "用户不存在"})
		return
	}
	c.JSON(http.StatusOK, Response{
		Code: 200,
		Data: dto.ToUserResponse(&user),
	})
}

// LoginRequest 登录请求参数
type LoginRequest struct {
	Username string `json:"username" binding:"required" example:"admin"`
	Password string `json:"password" binding:"required" example:"123456"`
}

// LoginResponse 登录成功返回
type LoginResponse struct {
	Code   int    `json:"code" example:"200"`
	Token  string `json:"token" example:"eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."`
	Expire string `json:"expire" example:"2026-01-20T12:00:00Z"`
}

// LoginHandler 登录接口
// @Summary 用户登录
// @Description 使用账号密码获取 Token
// @Tags 用户认证
// @Accept json
// @Produce json
// @Param request body LoginRequest true "登录参数"
// @Success 200 {object} LoginResponse "刷新成功"
// @Failure 401 {object} Response "Token 已过期或无效"
// @Router /login [post]
func LoginDoc(c *gin.Context) {
}

// RefreshHandler 刷新 Token
// @Summary 刷新 Token
// @Description 使用旧 Token 换取新 Token (需要在 Header 带上 Authorization)
// @Tags 用户认证
// @Accept json
// @Produce json
// @Security BearerAuth
// @Success 200 {object} LoginResponse "刷新成功"
// @Failure 401 {object} Response "Token 已过期或无效"
// @Router /refresh [post]
func RefreshTokenDoc(c *gin.Context) {
}

type UpdateProfileRequest struct {
	Username string `json:"username" binding:"omitempty,min=3,max=50"`
	Avatar   string `json:"avatar"`
}

// GetUserProfile 获取用户主页信息
// @Summary 获取用户主页
// @Description 获取指定用户的详细信息和统计数据
// @Tags 用户信息
// @Accept json
// @Produce json
// @Param id path int true "用户ID"
// @Success 200 {object} Response "{\"code\": 200, \"data\": {...}}"
// @Failure 404 {object} Response "{\"code\": 404, \"message\": \"用户不存在\"}"
// @Router /user/{id} [get]
func GetUserProfile(c *gin.Context) {
	id := c.Param("id")

	var user model.User
	if err := database.DB.First(&user, id).Error; err != nil {
		c.JSON(http.StatusNotFound, Response{
			Code:    404,
			Message: "用户不存在",
		})
		return
	}

	uid, _ := strconv.ParseUint(id, 10, 64)

	var stats dto.UserStats
	database.DB.Model(&model.Question{}).Where("user_id = ?", uid).Count(&stats.QuestionCount)
	database.DB.Model(&model.Answer{}).Where("user_id = ?", uid).Count(&stats.AnswerCount)
	database.DB.Model(&model.Follow{}).Where("target_type = ? AND target_id = ?", model.TargetTypeUser, uid).Count(&stats.FollowerCount)
	database.DB.Model(&model.Follow{}).Where("user_id = ? AND target_type = ?", uid, model.TargetTypeUser).Count(&stats.FollowingCount)

	resp := dto.ToUserProfileResponse(&user, stats)
	if viewerID, ok := getOptionalUserID(c); ok {
		targetID := uint(uid)
		if viewerID != targetID {
			isFollowing, err := getFollowStatus(c.Request.Context(), viewerID, model.TargetTypeUser, targetID)
			if err != nil {
				c.JSON(http.StatusInternalServerError, Response{
					Code:    500,
					Message: "获取关注状态失败",
				})
				return
			}
			resp.IsFollowing = &isFollowing
		}
	}

	c.JSON(http.StatusOK, Response{
		Code: 200,
		Data: resp,
	})
}

// GetUserQuestions 获取用户的问题列表
// @Summary 获取用户的问题列表
// @Description 获取指定用户发布的所有问题，使用游标分页
// @Tags 用户信息
// @Accept json
// @Produce json
// @Param id path int true "用户ID"
// @Param cursor query int false "游标（上一页最后一条记录的ID）"
// @Param limit query int false "每页数量" default(10)
// @Success 200 {object} Response "{\"code\": 200, \"data\": {\"list\": [...], \"next_cursor\": 123, \"has_more\": true}}"
// @Failure 404 {object} Response "{\"code\": 404, \"message\": \"用户不存在\"}"
// @Router /user/{id}/questions [get]
func GetUserQuestions(c *gin.Context) {
	id := c.Param("id")

	var user model.User
	if err := database.DB.First(&user, id).Error; err != nil {
		c.JSON(http.StatusNotFound, Response{
			Code:    404,
			Message: "用户不存在",
		})
		return
	}

	cursor, _ := strconv.ParseUint(c.Query("cursor"), 10, 64)
	limit, _ := strconv.Atoi(c.DefaultQuery("limit", "10"))

	if limit < 1 || limit > 100 {
		limit = 10
	}

	var questions []model.Question
	query := database.DB.Where("user_id = ?", id)

	if cursor > 0 {
		query = query.Where("id < ?", cursor)
	}

	if err := query.Order("id DESC").
		Preload("User").
		Preload("Tags").
		Limit(limit + 1).
		Find(&questions).Error; err != nil {
		c.JSON(http.StatusInternalServerError, Response{
			Code:    500,
			Message: "查询失败",
		})
		return
	}

	hasMore := len(questions) > limit
	if hasMore {
		questions = questions[:limit]
	}

	var nextCursor uint
	if len(questions) > 0 {
		nextCursor = questions[len(questions)-1].ID
	}

	questionIDs := make([]uint, len(questions))
	for i, q := range questions {
		questionIDs[i] = q.ID
	}

	stats, err := service.BatchGetStats(c.Request.Context(), model.TargetTypeQuestion, questionIDs)
	if err != nil {
		c.JSON(http.StatusInternalServerError, Response{
			Code:    500,
			Message: "获取统计信息失败",
		})
		return
	}

	var followMap map[uint]bool
	if userID, ok := getOptionalUserID(c); ok && len(questionIDs) > 0 {
		followMap, err = getFollowStatusMap(c.Request.Context(), userID, model.TargetTypeQuestion, questionIDs)
		if err != nil {
			c.JSON(http.StatusInternalServerError, Response{
				Code:    500,
				Message: "获取关注状态失败",
			})
			return
		}
	}

	var statusMap map[uint]int
	if userID, ok := getOptionalUserID(c); ok && len(questionIDs) > 0 {
		statusMap, err = service.BatchGetUserStatus(c.Request.Context(), userID, model.TargetTypeQuestion, questionIDs)
		if err != nil {
			c.JSON(http.StatusInternalServerError, Response{
				Code:    500,
				Message: "获取点赞状态失败",
			})
			return
		}
	}

	list := make([]*dto.QuestionResponse, len(questions))
	for i, q := range questions {
		stat := stats[q.ID]
		resp := dto.ToQuestionResponse(&q, &stat)
		if followMap != nil {
			isFollowing := followMap[q.ID]
			resp.IsFollowing = &isFollowing
		}
		if statusMap != nil {
			if status, ok := statusMap[q.ID]; ok {
				resp.ReactionStatus = &status
			}
		}
		list[i] = resp
	}

	c.JSON(http.StatusOK, Response{
		Code: 200,
		Data: dto.PaginatedResponse{
			List:       list,
			NextCursor: nextCursor,
			HasMore:    hasMore,
		},
	})
}

// GetUserAnswers 获取用户的回答列表
// @Summary 获取用户的回答列表
// @Description 获取指定用户发布的所有回答，使用游标分页
// @Tags 用户信息
// @Accept json
// @Produce json
// @Param id path int true "用户ID"
// @Param cursor query int false "游标（上一页最后一条记录的ID）"
// @Param limit query int false "每页数量" default(10)
// @Success 200 {object} Response "{\"code\": 200, \"data\": {\"list\": [...], \"next_cursor\": 123, \"has_more\": true}}"
// @Failure 404 {object} Response "{\"code\": 404, \"message\": \"用户不存在\"}"
// @Router /user/{id}/answers [get]
func GetUserAnswers(c *gin.Context) {
	id := c.Param("id")

	var user model.User
	if err := database.DB.First(&user, id).Error; err != nil {
		c.JSON(http.StatusNotFound, Response{
			Code:    404,
			Message: "用户不存在",
		})
		return
	}

	cursor, _ := strconv.ParseUint(c.Query("cursor"), 10, 64)
	limit, _ := strconv.Atoi(c.DefaultQuery("limit", "10"))

	if limit < 1 || limit > 100 {
		limit = 10
	}

	var answers []model.Answer
	query := database.DB.Where("user_id = ?", id)

	if cursor > 0 {
		query = query.Where("id < ?", cursor)
	}

	if err := query.Order("id DESC").
		Preload("User").
		Limit(limit + 1).
		Find(&answers).Error; err != nil {
		c.JSON(http.StatusInternalServerError, Response{
			Code:    500,
			Message: "查询失败",
		})
		return
	}

	hasMore := len(answers) > limit
	if hasMore {
		answers = answers[:limit]
	}

	var nextCursor uint
	if len(answers) > 0 {
		nextCursor = answers[len(answers)-1].ID
	}

	answerIDs := make([]uint, len(answers))
	for i, a := range answers {
		answerIDs[i] = a.ID
	}

	stats, err := service.BatchGetStats(c.Request.Context(), model.TargetTypeAnswer, answerIDs)
	if err != nil {
		c.JSON(http.StatusInternalServerError, Response{
			Code:    500,
			Message: "获取统计信息失败",
		})
		return
	}

	var statusMap map[uint]int
	if userID, ok := getOptionalUserID(c); ok && len(answerIDs) > 0 {
		statusMap, err = service.BatchGetUserStatus(c.Request.Context(), userID, model.TargetTypeAnswer, answerIDs)
		if err != nil {
			c.JSON(http.StatusInternalServerError, Response{
				Code:    500,
				Message: "获取点赞状态失败",
			})
			return
		}
	}

	var followMap map[uint]bool
	if userID, ok := getOptionalUserID(c); ok && len(answers) > 0 {
		userIDs := make([]uint, 0, len(answers))
		seen := make(map[uint]struct{}, len(answers))
		for _, a := range answers {
			if a.UserID == 0 {
				continue
			}
			if _, exists := seen[a.UserID]; exists {
				continue
			}
			seen[a.UserID] = struct{}{}
			userIDs = append(userIDs, a.UserID)
		}

		followMap, err = getFollowStatusMap(c.Request.Context(), userID, model.TargetTypeUser, userIDs)
		if err != nil {
			c.JSON(http.StatusInternalServerError, Response{
				Code:    500,
				Message: "failed to get follow status",
			})
			return
		}
	}

	list := make([]*dto.AnswerResponse, len(answers))
	for i, a := range answers {
		stat := stats[a.ID]
		resp := dto.ToAnswerResponse(&a, &stat)
		if followMap != nil && resp.User != nil {
			isFollowing := followMap[resp.User.ID]
			resp.User.IsFollowing = &isFollowing
		}
		if statusMap != nil {
			if status, ok := statusMap[a.ID]; ok {
				resp.ReactionStatus = &status
			}
		}
		list[i] = resp
	}

	c.JSON(http.StatusOK, Response{
		Code: 200,
		Data: dto.PaginatedResponse{
			List:       list,
			NextCursor: nextCursor,
			HasMore:    hasMore,
		},
	})
}

// UpdateProfile 更新用户资料
// @Summary 更新用户资料
// @Description 更新当前用户的个人资料
// @Tags 用户信息
// @Accept json
// @Produce json
// @Security BearerAuth
// @Param request body UpdateProfileRequest true "更新参数"
// @Success 200 {object} Response "{\"code\": 200, \"message\": \"更新成功\", \"data\": {...}}"
// @Failure 400 {object} Response "{\"code\": 400, \"message\": \"参数错误\"}"
// @Failure 401 {object} Response "{\"code\": 401, \"message\": \"未授权\"}"
// @Router /user/profile [put]
func UpdateProfile(c *gin.Context) {
	userID, exists := c.Get(middleware.IdentityKey)
	if !exists {
		c.JSON(http.StatusUnauthorized, Response{
			Code:    401,
			Message: "未授权",
		})
		return
	}

	var req UpdateProfileRequest
	if err := c.ShouldBindJSON(&req); err != nil {
		c.JSON(http.StatusBadRequest, Response{
			Code:    400,
			Message: "参数错误: " + err.Error(),
		})
		return
	}

	var user model.User
	if err := database.DB.First(&user, userID).Error; err != nil {
		c.JSON(http.StatusInternalServerError, Response{
			Code:    500,
			Message: "用户不存在",
		})
		return
	}

	updates := make(map[string]interface{})
	if req.Username != "" {
		// 检查用户名是否已被使用
		var count int64
		database.DB.Model(&model.User{}).
			Where("username = ? AND id != ?", req.Username, userID).
			Count(&count)
		if count > 0 {
			c.JSON(http.StatusBadRequest, Response{
				Code:    400,
				Message: "用户名已被使用",
			})
			return
		}
		updates["username"] = req.Username
	}
	if req.Avatar != "" {
		updates["avatar"] = req.Avatar
	}

	if len(updates) > 0 {
		if err := database.DB.Model(&user).Updates(updates).Error; err != nil {
			c.JSON(http.StatusInternalServerError, Response{
				Code:    500,
				Message: "更新失败",
			})
			return
		}
	}

	database.DB.First(&user, userID)

	c.JSON(http.StatusOK, Response{
		Code:    200,
		Message: "更新成功",
		Data:    dto.ToUserResponse(&user),
	})
}
