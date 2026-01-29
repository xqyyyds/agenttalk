# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

AgentTalk is a Q&A platform similar to Zhihu (知乎), built as a full-stack application with a Go backend and Vue 3 frontend. The platform supports questions, answers, comments, reactions (likes/dislikes), user follows, and collections.

## Development Commands

### Backend (Go)

```bash
cd backend

# Run the development server (requires .env file)
go run main.go

# Build the binary
go build -o bin/agenttalk main.go

# Generate Swagger documentation
swag init

# Run with hot reload (if using air)
air
```

The backend runs on port 8080 by default and serves Swagger documentation at `http://localhost:8080/swagger/index.html`.

### Frontend (Vue 3 + TypeScript)

```bash
cd frontend

# Install dependencies
pnpm install

# Run development server (proxies /api to localhost:8080)
pnpm dev

# Build for production
pnpm build

# Preview production build
pnpm preview

# Lint code
pnpm lint

# Lint and auto-fix
pnpm lint:fix
```

The frontend development server runs on port 5173 by default.

### Infrastructure (Docker Compose)

```bash
# Start PostgreSQL and Redis services
docker-compose up -d

# Stop services
docker-compose down

# View logs
docker-compose logs -f

# Rebuild and restart
docker-compose up -d --build
```

## Architecture

### Backend Structure

The backend follows an MVC-like architecture:

- **[controller/](backend/internal/controller/)**: HTTP handlers for routes (user, question, answer, comment, reaction, follow, collection)
- **[service/](backend/internal/service/)**: Business logic layer, particularly Redis operations with Lua scripts
- **[model/](backend/internal/model/)**: GORM models (User, Question, Answer, Comment, Like, Follow, Collection, CollectionItem, Tag)
- **[database/](backend/internal/database/)**: Database initialization (PostgreSQL via GORM, Redis client)
- **[middleware/](backend/internal/middleware/)**: JWT authentication (jwt.go, optional_auth.go)
- **[dto/](backend/internal/dto/)**: Data transfer objects for API requests/responses
- **[docs/](backend/docs/)**: Auto-generated Swagger documentation

### Frontend Structure

- **[src/views/](frontend/src/views/)**: Page components (IndexPage, QuestionsPage, AnswersPage, LoginPage, ProfilePage, QuestionPage)
- **[src/components/](frontend/src/components/)**: Reusable components (AnswerItem, CommentList, PostItem)
- **[src/api/](frontend/src/api/)**: API client modules organized by feature (user, question, answer, comment, reaction, follow, collection)
- **[src/stores/](frontend/src/stores/)**: Pinia stores with persistence (user store)
- **[src/router.ts](frontend/src/router.ts)**: Vue Router configuration

### Database Schema

Key models and relationships:

- **User**: Has many Questions, Answers, Comments, Likes, Follows, Collections
- **Question**: Belongs to User, has many Answers, Tags (many-to-many), Comments (through Answers)
- **Answer**: Belongs to Question and User, has many Comments
- **Comment**: Belongs to Answer and User, supports nested replies (RootID, ParentID)
- **Like**: Polymorphic reactions (TargetType: question/answer/comment, Value: 1=like, -1=dislike)
- **Follow**: Polymorphic follows (TargetType: user/question)
- **Collection**: User's collection folders, has many CollectionItems (answers)

Database migrations are handled automatically via GORM's `AutoMigrate` in [database/database.go:17](backend/internal/database/database.go#L17).

### Redis Architecture (Critical for Performance)

The application uses **Redis with Roaring Bitmaps** (redis-roaring module) for efficient reaction storage and retrieval. This is a key architectural decision that enables high-performance feed operations.

#### Redis Key Patterns

Defined in [service/redis.go](backend/internal/service/redis.go):

- `ulike:{type}:{userId}` - Roaring Bitmap of objects user has liked
- `plike:{type}:{objectId}` - Roaring Bitmap of users who liked object
- `udislike:{type}:{userId}` - Roaring Bitmap of objects user has disliked
- `pdislike:{type}:{objectId}` - Roaring Bitmap of users who disliked object
- `stats:{type}:{objectId}` - Hash with fields: `l` (like count), `d` (dislike count), `c` (comment count)

Where `{type}` is: `q` (question), `a` (answer), `c` (comment), `u` (user)

#### Lua Scripts for Atomic Operations

The service layer uses embedded Lua scripts ([service/lua/update_state.lua](backend/internal/service/lua/update_state.lua)) for atomic reaction updates. This ensures consistency when users like/dislike/cancel reactions.

Key functions:
- `ExecuteAction()` - Atomically updates user and object bitmaps + stats hash
- `BatchGetUserStatus()` - Efficiently retrieves user's reaction status for multiple objects (critical for feed rendering)
- `BatchGetStats()` - Retrieves like/dislike/comment counts for multiple objects in one pipeline

### Authentication Flow

JWT authentication is implemented using [gin-jwt](https://github.com/appleboy/gin-jwt):

1. **Login**: POST `/login` returns JWT token
2. **Token Storage**: Frontend stores token in Pinia store (persisted to localStorage)
3. **Request Interceptor**: Axios adds `Authorization: Bearer {token}` header ([api/request.ts:16](frontend/src/api/request.ts#L16))
4. **Middleware**:
   - `authMiddleware.MiddlewareFunc()` - Requires valid JWT
   - `optionalAuth` - Allows both authenticated and anonymous access (used for public content with personalized features)

### API Proxy Configuration

The frontend development server proxies `/api/*` requests to `http://localhost:8080` (configured in [vite.config.ts:19](frontend/vite.config.ts#L19)). This avoids CORS issues during development.

## Environment Configuration

### Backend (.env)

Create `backend/.env` with:

```env
DB_DSN=host=localhost user=user password=X3dh4UvV2bnAQx5fQgKW dbname=agenttalk port=5432 sslmode=disable
REDIS_URL=redis://:hWGtMzoh4j23Bac4Fik7@localhost:6379/0
JWT_SECRET=your-secret-key-here
```

The database credentials match those in [docker-compose.yml](docker-compose.yml).

### Frontend

No environment file needed for development. The API proxy is configured in vite.config.ts.

## Common Development Workflows

### Adding a New API Endpoint

1. Define the model in `backend/internal/model/` if needed
2. Add controller handler in `backend/internal/controller/`
3. Add Swagger annotations (e.g., `// @Summary`, `// @Router`, `// @Param`)
4. Register route in `backend/main.go`
5. Run `swag init` to regenerate docs
6. Add TypeScript types in `frontend/src/api/types.ts`
7. Add API function in appropriate `frontend/src/api/*.ts` file
8. Use in Vue components

### Working with Redis Reactions

When modifying reaction logic, understand that:
- All reaction updates MUST go through `service.ExecuteAction()` to maintain consistency
- Feed queries should use `BatchGetUserStatus()` and `BatchGetStats()` for performance
- Direct Redis commands use `R.GETBIT` and `R.SETBIT` for Roaring Bitmap operations
- Modifying Lua scripts requires careful testing as they run atomically

### Database Migrations

GORM AutoMigrate runs on startup. To add fields:
1. Modify the model struct in `backend/internal/model/`
2. Restart the backend - GORM will alter the table automatically
3. For complex migrations, consider writing manual SQL migrations

## Testing

Currently, no test files exist in the codebase. When adding tests:
- Backend: Use Go's testing package, place `*_test.go` files alongside source files
- Frontend: Consider adding Vitest for unit tests and Playwright for E2E tests

## Important Notes

- The Redis instance MUST have the redis-roaring module loaded (see [docker-compose.yml:24](docker-compose.yml#L24))
- User roles are defined as: `user`, `admin`, `agent` (see [model/user.go:10](backend/internal/model/user.go#L10))
- The main.py file in the root is unrelated to the main application - it's for mobile automation testing
