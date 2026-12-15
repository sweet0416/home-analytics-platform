<template>
  <main class="login-page">
    <section class="login-landscape" aria-label="家庭数据中心">
      <img class="login-image" src="@/assets/brand/lake.webp" alt="" fetchpriority="high" />
      <div class="login-identity"><HomeBrand /><span>家庭数据中心</span></div>
      <div class="login-time"><time :datetime="time">{{ time }}</time><span>{{ day }}</span></div>
    </section>

    <section class="login-panel" aria-label="管理员登录">
      <form class="login-card" @submit.prevent="submit">
        <h1>欢迎回家<span>。</span></h1>
        <p class="login-intro">登录你的 HAP 家庭数据中心</p>
        <div class="login-field">
          <label for="username">用户名</label>
          <div class="login-input-wrap">
            <User aria-hidden="true" />
            <input id="username" v-model="username" name="username" type="text" autocomplete="username" placeholder="请输入用户名" autocapitalize="none" spellcheck="false" required />
          </div>
        </div>
        <div class="login-field">
          <label for="password">密码</label>
          <div class="login-input-wrap">
            <Lock aria-hidden="true" />
            <input id="password" ref="passwordInput" v-model="password" name="password"
              :type="passwordVisible ? 'text' : 'password'" autocomplete="current-password"
              placeholder="请输入密码" required :aria-describedby="error ? 'login-error' : undefined"
              @keydown="checkCaps" @keyup="checkCaps" @blur="caps = false" />
            <button class="login-visibility" type="button" :aria-label="passwordVisible ? '隐藏密码' : '显示密码'"
              :aria-pressed="passwordVisible" @click="passwordVisible = !passwordVisible">
              <Hide v-if="passwordVisible" aria-hidden="true" /><View v-else aria-hidden="true" />
            </button>
          </div>
          <span v-if="caps" class="login-caps" role="status">大写锁定已开启</span>
        </div>
        <p v-if="error" id="login-error" class="login-error" role="alert">{{ error }}</p>
        <button class="login-submit" type="submit" :disabled="busy" :aria-busy="busy">
          {{ busy ? '登录中…' : '登录' }}
          <Loading v-if="busy" aria-hidden="true" class="login-spinner" /><Right v-else aria-hidden="true" />
        </button>
        <p class="login-note">
          <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round" aria-hidden="true">
            <path d="M12 2 3 6v6c0 4.3 4.5 8.2 9 10 4.5-1.8 9-5.7 9-10V6z"/><path d="m8 12 3 3 5-6"/>
          </svg>
          仅限管理员访问
        </p>
      </form>
    </section>
  </main>
</template>

<script setup lang="ts">
import { Hide, Loading, Lock, Right, User, View } from '@element-plus/icons-vue';
import HomeBrand from '@/components/common/HomeBrand.vue';
import { useClock } from '@/components/common/useClock';
import { ref } from 'vue';
import { isAxiosError } from 'axios';
import { useRoute, useRouter } from 'vue-router';
import { postApiData, setCsrfToken } from '@/api/client';
import { returnPath } from '@/router/returnPath';
import './login.css';

const { time, day } = useClock();
const caps = ref(false);
function checkCaps(event: KeyboardEvent) {
  caps.value = event.getModifierState('CapsLock');
}
const route = useRoute();
const router = useRouter();
const username = ref('admin');
const password = ref('');
const passwordInput = ref<HTMLInputElement | null>(null);
const passwordVisible = ref(false);
const error = ref('');
const busy = ref(false);

async function submit(): Promise<void> {
  if (busy.value) return;
  busy.value = true;
  error.value = '';
  try {
    const session = await postApiData<{ csrf_token: string }, { username: string; password: string }>(
      '/auth/login', { username: username.value, password: password.value },
    );
    setCsrfToken(session.csrf_token);
    await router.replace(returnPath(route.query.redirect));
  } catch (cause) {
    const status = isAxiosError(cause) ? cause.response?.status : undefined;
    if (status === 401) {
      error.value = '用户名或密码不正确，请重新输入。';
      password.value = '';
      passwordInput.value?.focus();
    } else if (status === 429) {
      error.value = '登录尝试过于频繁，请稍后再试。';
    } else {
      error.value = '暂时无法登录，请检查服务或网络后重试。';
    }
  } finally {
    busy.value = false;
  }
}
</script>
