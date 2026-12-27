import { createRouter, createWebHashHistory } from 'vue-router'
import { auth, getToken } from './store'

const routes = [
  { path: '/login', name: 'login', component: () => import('./views/Login.vue'), meta: { public: true } },
  {
    path: '/',
    redirect: () => (auth.user?.role === 'teacher' ? '/teacher/jobs' : '/jobs'),
  },
  { path: '/jobs', name: 'jobs', component: () => import('./views/Jobs.vue') },
  { path: '/jobs/new', name: 'job-submit', component: () => import('./views/JobSubmit.vue') },
  { path: '/jobs/:id', name: 'job-detail', component: () => import('./views/JobDetail.vue') },
  { path: '/profile', name: 'profile', component: () => import('./views/Profile.vue') },
  { path: '/resume', name: 'resume', component: () => import('./views/Resume.vue') },
  { path: '/interview/:jobId', name: 'interview', component: () => import('./views/Interview.vue') },
  { path: '/report/:id', name: 'report', component: () => import('./views/Report.vue') },
  {
    path: '/teacher/jobs',
    name: 'teacher-jobs',
    component: () => import('./views/TeacherJobs.vue'),
    meta: { role: 'teacher' },
  },
  {
    path: '/teacher/jobs/new',
    name: 'teacher-job-new',
    component: () => import('./views/TeacherJobEdit.vue'),
    meta: { role: 'teacher' },
  },
  {
    path: '/teacher/jobs/:id/edit',
    name: 'teacher-job-edit',
    component: () => import('./views/TeacherJobEdit.vue'),
    meta: { role: 'teacher' },
  },
  {
    path: '/teacher/recommend/:jobId',
    name: 'teacher-recommend',
    component: () => import('./views/Recommend.vue'),
    meta: { role: 'teacher' },
  },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

const router = createRouter({
  history: createWebHashHistory(),
  routes,
})

router.beforeEach((to) => {
  if (to.meta.public) {
    // 已登录再访问登录页，直接回首页
    if (getToken()) return '/'
    return true
  }
  if (!getToken()) {
    return { path: '/login', query: { redirect: to.fullPath } }
  }
  if (to.meta.role && auth.user?.role !== to.meta.role) {
    return '/'
  }
  return true
})

export default router
