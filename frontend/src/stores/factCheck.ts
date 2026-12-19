import { defineStore } from 'pinia'
import { ref } from 'vue'
import { type Report, verify } from '../api/factChecks'

export const useFactCheckStore = defineStore('factCheck', () => {
  const status = ref<'idle' | 'loading' | 'error' | 'done'>('idle')
  const reports = ref<Report[]>([])

  async function start(text: string) {
    status.value = 'loading'
    try {
      reports.value = await verify(text)
      status.value = 'done'
    } catch {
      status.value = 'error'
    }
  }

  return { status, reports, start }
})
