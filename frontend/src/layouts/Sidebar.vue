<template>
  <nav class="sidebar" aria-label="主导航">
    <RouterLink class="brand" to="/" aria-label="HAP 首页" @click="emit('navigate')">
      <HomeBrand />
    </RouterLink>
    <div v-for="section in sections" :key="section.title" class="nav-group"
      :class="{ planned: section.planned }" role="group" :aria-label="section.title">
      <div class="nav-heading" aria-hidden="true">{{ section.title }}</div>
      <RouterLink v-for="item in section.items" :key="item.path" :to="item.path" class="nav-item"
        :class="{ 'is-active': active(item.path) }"
        :aria-label="label(item.label, section.planned)" :title="label(item.label, section.planned)"
        :aria-current="active(item.path) ? 'page' : undefined" @click="emit('navigate')">
        <component :is="item.icon" class="nav-icon" aria-hidden="true" />
        <span>{{ item.label }}</span>
      </RouterLink>
    </div>
  </nav>
</template>

<script setup lang="ts">
import { useRoute } from 'vue-router';
import HomeBrand from '@/components/common/HomeBrand.vue';
import { isSection, sections } from './navigation';

const emit = defineEmits<{ navigate: [] }>();
const route = useRoute();
const active = (path: string) => route.name !== 'not-found' && isSection(path, route.path);
const label = (text: string, planned?: boolean) => planned ? text + '（预留）' : text;
</script>
