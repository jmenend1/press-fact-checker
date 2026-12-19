<script setup lang="ts">
import type { Report } from '../api/factChecks'
import { CONFIDENCE_LABELS } from '../verdicts'
import VerdictBadge from './VerdictBadge.vue'

defineProps<{ report: Report }>()

const formatDate = (iso: string) =>
  new Date(iso).toLocaleDateString('es-ES', { dateStyle: 'long' })
</script>

<template>
  <article>
    <h2>«{{ report.claim.literal_text }}»</h2>

    <h3>Datos oficiales</h3>
    <ul>
      <li v-for="evidence in report.evidence" :key="evidence.evidence_id">
        <a :href="evidence.url" rel="noopener noreferrer">{{ evidence.source }}</a>
        <span class="muted"> · consultado el {{ formatDate(evidence.retrieved_at) }}</span>
      </li>
    </ul>

    <!-- Después de las evidencias, a propósito (hito 8, punto 8.3) -->
    <h3>Propuesta de la IA</h3>
    <VerdictBadge :verdict="report.proposal.verdict" />
    <p>{{ report.proposal.justification }}</p>
    <p v-if="report.proposal.confidence" class="muted">
      Confianza {{ CONFIDENCE_LABELS[report.proposal.confidence] }}
    </p>
  </article>
</template>

<style scoped>
article {
  padding-top: var(--space-4);
  border-top: 1px solid var(--color-border);
}
.muted {
  color: var(--color-text-muted);
}
</style>
