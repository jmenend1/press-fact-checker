<script setup lang="ts">
import { storeToRefs } from 'pinia'
import ClaimReport from '../components/ClaimReport.vue'
import StateMessage from '../components/StateMessage.vue'
import { useFactCheckStore } from '../stores/factCheck'

const EXAMPLE = 'El paro juvenil bajó un 10 % en 2024'

const store = useFactCheckStore()
const { status, reports } = storeToRefs(store)
</script>

<template>
  <main>
    <h1>Verificación de datos</h1>
    <p>
      Versión de prueba: solo muestra la ficha fija de este ejemplo. Todavía no analiza textos.
    </p>
    <blockquote>{{ EXAMPLE }}</blockquote>
    <button type="button" :disabled="status === 'loading'" @click="store.start(EXAMPLE)">
      Verificar el ejemplo
    </button>

    <section aria-label="Resultado">
      <StateMessage v-if="status === 'loading'" kind="loading" title="Verificando…">
        Buscando los datos oficiales.
      </StateMessage>
      <StateMessage v-else-if="status === 'error'" kind="error" title="No se ha podido verificar">
        El servidor no responde. Vuelve a intentarlo en unos segundos.
      </StateMessage>
      <StateMessage
        v-else-if="status === 'done' && !reports.length"
        kind="empty"
        title="No hay afirmaciones que verificar"
      >
        El texto no contiene cifras que se puedan comprobar con datos oficiales.
      </StateMessage>
      <template v-else-if="status === 'done'">
        <ClaimReport v-for="(report, index) in reports" :key="index" :report="report" />
      </template>
    </section>
  </main>
</template>
