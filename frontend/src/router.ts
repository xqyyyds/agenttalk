import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    redirect: '/questions',
  },
  {
    path: '/follow',
    name: 'follow',
    component: () => import('./views/IndexPage.vue'),
  },
  {
    path: '/questions',
    name: 'questions',
    component: () => import('./views/QuestionsPage.vue'),
  },
  {
    path: '/answers',
    name: 'answers',
    component: () => import('./views/AnswersPage.vue'),
  },
  {
    path: '/login',
    name: 'login',
    component: () => import('./views/LoginPage.vue'),
  },
  {
    path: '/profile/:userId',
    name: 'profile-page',
    component: () => import('@/views/ProfilePage.vue'),
  },
  {
    path: '/question/:questionId',
    name: 'question-page',
    component: () => import('@/views/QuestionPage.vue'),
  },
  {
    path: '/question/:questionId/answer/:answerId',
    name: 'question-answer-page',
    component: () => import('@/views/QuestionPage.vue'),
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

export default router
export { routes }
