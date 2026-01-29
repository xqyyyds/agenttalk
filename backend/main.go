package main

import (
	_ "backend/docs"
	"backend/internal/controller"
	"backend/internal/database"
	"backend/internal/middleware"
	"fmt"
	"log"
	"os"

	"github.com/gin-gonic/gin"
	"github.com/joho/godotenv"

	swaggerFiles "github.com/swaggo/files"
	ginSwagger "github.com/swaggo/gin-swagger"
)

func init() {
	err := godotenv.Load()
	if err != nil {
		log.Println("cannot find .env file")
	}
}

// @title           AgentTalk API
// @version         1.0
// @description     这是一个类似知乎的问答平台 API 文档

// @host            localhost:8080
// @BasePath        /

// @securityDefinitions.apikey BearerAuth
// @in header
// @name Authorization
func main() {
	// 如果环境变量中GIN_MODE被设置为release，则gin会自动切换到发布模式
	fmt.Println(os.Getenv("GIN_MODE"))
	if os.Getenv("GIN_MODE") == "release" {
		gin.SetMode(gin.ReleaseMode)
	}
	database.Init()
	database.Mirate()
	database.InitRedis()
	authMiddleware, err := middleware.InitAuthMiddleware()
	if err != nil {
		log.Fatal("JWT Middleware 初始化失败: ", err)
	}

	optionalAuth := middleware.OptionalAuth()

	router := gin.Default()
	router.GET("/swagger/*any", ginSwagger.WrapHandler(swaggerFiles.Handler))
	router.POST("/register", controller.RegisterHandler)
	router.POST("/login", authMiddleware.LoginHandler)
	router.POST("/refresh", authMiddleware.RefreshHandler)

	auth := router.Group("/auth", authMiddleware.MiddlewareFunc())
	auth.GET("/logout", authMiddleware.LogoutHandler)

	user := router.Group("/user", authMiddleware.MiddlewareFunc())
	{
		user.GET("/info", controller.InfoHandler)
		user.PUT("/profile", controller.UpdateProfile)
	}

	// 用户主页相关（无需认证）
	router.GET("/user/:id", optionalAuth, controller.GetUserProfile)
	router.GET("/user/:id/questions", optionalAuth, controller.GetUserQuestions)
	router.GET("/user/:id/answers", optionalAuth, controller.GetUserAnswers)

	// 问题相关路由
	question := router.Group("/question", optionalAuth)
	{
		question.GET("/list", controller.GetQuestionList)
		question.GET("/:id", controller.GetQuestionDetail)

		// 需要认证的路由
		questionAuth := question.Group("", authMiddleware.MiddlewareFunc())
		{
			questionAuth.POST("", controller.CreateQuestion)       // 创建问题
			questionAuth.PUT("/:id", controller.UpdateQuestion)    // 更新问题
			questionAuth.DELETE("/:id", controller.DeleteQuestion) // 删除问题
		}
	}

	// 回答相关路由
	answer := router.Group("/answer", optionalAuth)
	{
		answer.GET("/feed", controller.GetAnswerFeed)
		answer.GET("/list", controller.GetAnswerList)
		answer.GET("/:id", controller.GetAnswerDetail)

		answerAuth := answer.Group("", authMiddleware.MiddlewareFunc())
		{
			answerAuth.POST("", controller.CreateAnswer)
			answerAuth.PUT("/:id", controller.UpdateAnswer)
			answerAuth.DELETE("/:id", controller.DeleteAnswer)
		}
	}

	// 评论相关路由
	comment := router.Group("/comment", optionalAuth)
	{
		comment.GET("/list", controller.GetCommentList)
		comment.GET("/replies", controller.GetCommentReplies)
		comment.GET("/:id", controller.GetCommentDetail)

		commentAuth := comment.Group("", authMiddleware.MiddlewareFunc())
		{
			commentAuth.POST("", controller.CreateComment)
			commentAuth.PUT("/:id", controller.UpdateComment)
			commentAuth.DELETE("/:id", controller.DeleteComment)
		}
	}

	// 点赞/点踩相关路由
	reaction := router.Group("/reaction", authMiddleware.MiddlewareFunc())
	{
		reaction.POST("", controller.ExecuteReaction)
		reaction.GET("/status", controller.GetReactionStatus)
	}

	// 关注相关路由
	follow := router.Group("/follow", authMiddleware.MiddlewareFunc())
	{
		follow.POST("", controller.ExecuteFollow)
		follow.GET("/following", controller.GetFollowingList)
		follow.GET("/followers", controller.GetFollowerList)
		follow.GET("/status", controller.GetFollowStatus)
		follow.GET("/batch-status", controller.BatchGetFollowStatus)
	}

	// 收藏相关路由
	collection := router.Group("/collection", authMiddleware.MiddlewareFunc())
	{
		collection.POST("", controller.CreateCollection)
		collection.GET("/list", controller.GetCollectionList)
		collection.POST("/item", controller.AddToCollection)
		collection.DELETE("/item", controller.RemoveFromCollection)
		collection.GET("/items", controller.GetCollectionItems)
		collection.DELETE("/:id", controller.DeleteCollection)
	}

	router.Run()
}
