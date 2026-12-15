<template>
  <component
    :is="as"
    ref="root"
    class="reveal-content"
    :class="{ 'is-visible': isVisible, 'is-disabled': disabled }"
    :style="revealStyle"
    v-bind="$attrs"
  >
    <slot />
  </component>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue';

defineOptions({
  inheritAttrs: false,
});

const props = withDefaults(
  defineProps<{
    as?: string;
    delay?: number;
    distance?: number;
    duration?: number;
    disabled?: boolean;
    once?: boolean;
  }>(),
  {
    as: 'div',
    delay: 0,
    distance: 14,
    duration: 520,
    disabled: false,
    once: true,
  },
);

const root = ref<HTMLElement | null>(null);
const isVisible = ref(props.disabled);
let observer: IntersectionObserver | null = null;

const revealStyle = computed(() => ({
  '--reveal-delay': `${props.delay}ms`,
  '--reveal-distance': `${props.distance}px`,
  '--reveal-duration': `${props.duration}ms`,
}));

onMounted(() => {
  if (props.disabled || typeof window === 'undefined' || !('IntersectionObserver' in window)) {
    isVisible.value = true;
    return;
  }

  const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (prefersReducedMotion) {
    isVisible.value = true;
    return;
  }

  observer = new IntersectionObserver(
    ([entry]) => {
      if (!entry) return;
      isVisible.value = entry.isIntersecting;
      if (entry.isIntersecting && props.once) {
        observer?.disconnect();
      }
    },
    { threshold: 0 },
  );

  if (root.value) {
    observer.observe(root.value);
  }
});

onBeforeUnmount(() => {
  observer?.disconnect();
});
</script>

<style scoped>
/* Operational data should be visible even before an intersection event. */
@media (prefers-reduced-motion: no-preference) {
  .reveal-content.is-visible:not(.is-disabled) {
    animation: settle 170ms ease-out;
  }
}
@keyframes settle {
  from { opacity: .88; }
  to { opacity: 1; }
}
</style>
