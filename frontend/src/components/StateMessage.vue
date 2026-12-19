<script setup lang="ts">
defineProps<{ kind: 'loading' | 'error' | 'empty'; title: string }>()
</script>

<template>
  <div class="state" :class="kind" :role="kind === 'error' ? 'alert' : 'status'">
    <p class="title">
      {{ title }}
    </p>
    <p><slot /></p>
  </div>
</template>

<style scoped>
.state {
  padding: var(--space-4);
  border-left: 4px solid var(--color-border);
}
.title {
  font-weight: 600;
}
.error {
  border-color: var(--color-error);
}
.error .title {
  color: var(--color-error);
}
.loading {
  animation: pulse 1.5s ease-in-out infinite alternate;
}
@keyframes pulse {
  to {
    border-color: var(--color-action);
  }
}
@media (prefers-reduced-motion: reduce) {
  .loading {
    animation: none;
  }
}
</style>
