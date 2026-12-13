import { createRouter, createWebHistory } from 'vue-router'
import Dashboard from '../views/Dashboard.vue'
import TrafficNetwork from '../views/TrafficNetwork.vue'
import Evaluation from '../views/Evaluation.vue'
import Navigation from '../views/Navigation.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      alias: '/index.html',
      name: 'dashboard',
      component: Dashboard,
      meta: { title: '系统总览' },
    },
    {
      path: '/traffic',
      alias: ['/nyctaxi.html', '/taxinyc.html'],
      name: 'traffic',
      component: TrafficNetwork,
      meta: { title: '纽约区域网络' },
    },
    {
      path: '/evaluation',
      alias: '/evaluation.html',
      name: 'evaluation',
      component: Evaluation,
      meta: { title: '预测评估' },
    },
    {
      path: '/navigation',
      alias: '/navigation.html',
      name: 'navigation',
      component: Navigation,
      meta: { title: '导航实验' },
    },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})
router.beforeEach(({ name, query }) => {
  if (name === 'dashboard' && ('forecast' in query || 'target' in query)) {
    return { name: 'navigation', query }
  }
})
router.afterEach((to) => {
  document.title = to.meta.title + ' · 行迹'
})
export default router
