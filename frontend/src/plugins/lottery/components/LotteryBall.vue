<template>
  <span class="lottery-ball" :class="area">{{ formatted }}</span>
</template>

<script setup lang="ts">
import { computed } from 'vue';

const props = defineProps<{
  value: number;
  area: 'front' | 'back';
}>();

const formatted = computed(() => String(props.value).padStart(2, '0'));
</script>

<style scoped>
.lottery-ball {
  display: inline-grid;
  flex: none;
  width: var(--ball-size, 28px);
  height: var(--ball-size, 28px);
  place-items: center;
  border-radius: 50%;
  font-size: var(--ball-font, 13px);
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  line-height: 1;
  background: color-mix(in srgb, currentColor 13%, transparent);
  color: var(--color-primary);
}

.lottery-ball.back { color: var(--color-accent); }
</style>
