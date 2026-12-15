<template>
  <div class="disclaimer" role="note">
    <InfoFilled aria-hidden="true" />
    <span>{{ text }}</span>
  </div>
</template>

<script setup lang="ts">
import { InfoFilled } from '@element-plus/icons-vue';

defineProps<{
  text: string;
}>();
</script>

<style scoped>
.disclaimer {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  color: var(--color-text-soft);
  padding-block: 4px;
  font-size: 13px;
  line-height: 1.65;
  overflow-wrap: anywhere;
}

.disclaimer svg {
  flex: none;
  margin-top: 3px;
  width: 15px;
  color: var(--color-accent);
}
</style>
