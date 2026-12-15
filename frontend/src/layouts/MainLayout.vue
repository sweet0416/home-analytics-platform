<template>
  <div class="app-shell" :class="{ compact }">
    <a class="skip" href="#main-area" @click.prevent="main?.focus()">跳至内容</a>
    <Sidebar class="desktop-nav" />
    <el-drawer v-model="drawer" direction="ltr" class="home-drawer" size="min(302px, 88vw)"
      title="主导航" :with-header="false" destroy-on-close append-to-body>
      <button type="button" aria-label="关闭导航" class="icon-button drawer-close" @click="drawer = false">
        <Close aria-hidden="true" />
      </button>
      <Sidebar @navigate="drawer = false" />
    </el-drawer>
    <div class="app-main">
      <TopBar :compact="compact" @menu="drawer = true" @toggle="toggle" />
      <main id="main-area" ref="main" tabindex="-1" class="content-shell">
        <RouterView />
      </main>
    </div>
  </div>
</template>

<script setup lang="ts">
import { Close } from '@element-plus/icons-vue';
import { onBeforeUnmount, onMounted, ref, watch } from 'vue';
import { useRoute } from 'vue-router';
import Sidebar from './Sidebar.vue';
import TopBar from './TopBar.vue';

const route = useRoute();
const main = ref<HTMLElement>();
const drawer = ref(false);
const compact = ref(false);
const mobile = window.matchMedia('(max-width: 840px)');
const close = () => { drawer.value = false; };
onMounted(() => {
  mobile.addEventListener('change', close);
  try { compact.value = localStorage.getItem('hap-nav') === 'compact'; } catch { /* tab only */ }
});
onBeforeUnmount(() => mobile.removeEventListener('change', close));
watch(() => route.path, close);
function toggle() {
  compact.value = !compact.value;
  try { localStorage.setItem('hap-nav', compact.value ? 'compact' : 'full'); } catch { /* tab only */ }
  requestAnimationFrame(() => window.dispatchEvent(new Event('resize')));
}
</script>
