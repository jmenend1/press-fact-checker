import { createRouter, type RouterHistory } from 'vue-router'
import HomeView from './views/HomeView.vue'
import NotFoundView from './views/NotFoundView.vue'

export function buildRouter(history: RouterHistory) {
  return createRouter({
    history,
    routes: [
      { path: '/', component: HomeView },
      { path: '/:path(.*)*', component: NotFoundView },
    ],
  })
}
