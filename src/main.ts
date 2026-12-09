import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router'
import './assets/css/tailwind.css'

/**
 * Candy 3D 应用入口：挂载 Pinia 状态管理与 Vue Router
 */
const app = createApp(App)

app.use(createPinia())
app.use(router)

app.mount('#app')
