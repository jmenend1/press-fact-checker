<script setup lang="ts">
import { type Verdict, VERDICTS } from '../verdicts'

defineProps<{ verdict: Verdict }>()
</script>

<template>
  <span class="badge" :data-verdict="verdict">
    <span aria-hidden="true">{{ VERDICTS[verdict].icon }}</span>
    {{ VERDICTS[verdict].label }}
  </span>
</template>

<style scoped>
.badge {
  display: inline-flex;
  gap: var(--space-2);
  padding: var(--space-1) var(--space-3);
  border: 1px solid currentcolor;
  border-radius: var(--radius);
  font-weight: 600;
}
[data-verdict='TRUE'] {
  color: var(--verdict-true);
  background: var(--verdict-true-background);
}
[data-verdict='MOSTLY_TRUE'] {
  color: var(--verdict-mostly-true);
  background: var(--verdict-mostly-true-background);
}
[data-verdict='MISLEADING'] {
  color: var(--verdict-misleading);
  background: var(--verdict-misleading-background);
}
[data-verdict='FALSE'] {
  color: var(--verdict-false);
  background: var(--verdict-false-background);
}
[data-verdict='UNVERIFIABLE'] {
  color: var(--verdict-unverifiable);
  background: var(--verdict-unverifiable-background);
}
</style>
