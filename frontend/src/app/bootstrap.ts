import ElementPlus, { ElMessage } from 'element-plus';
import 'element-plus/dist/index.css';
import 'element-plus/theme-chalk/dark/css-vars.css';
import zhCn from 'element-plus/es/locale/lang/zh-cn';
import { createPinia } from 'pinia';
import { createApp } from 'vue';

import App from './App.vue';
import { router } from '@/router';
import '@/styles/variables.css';
import '@/styles/global.css';
import '@/styles/theme-dark.css';
import '@/styles/product.css';
import '@/styles/navigation.css';

const app = createApp(App);

window.addEventListener('vite:preloadError', () => {
  ElMessage.error({
    message: '页面资源未能加载。请检查网络，或刷新浏览器获取新版本后重试。',
    duration: 0,
    showClose: true,
    grouping: true,
  });
});

app.use(createPinia());
app.use(router);
app.use(ElementPlus, { locale: zhCn });
app.mount('#app');
