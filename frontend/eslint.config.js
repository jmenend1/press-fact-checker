import vue from 'eslint-plugin-vue'
import tseslint from 'typescript-eslint'

export default tseslint.config(
  { ignores: ['dist', 'coverage'] },
  tseslint.configs.recommended,
  vue.configs['flat/recommended'],
  {
    files: ['**/*.vue'],
    languageOptions: { parserOptions: { parser: tseslint.parser } },
  },
  {
    rules: {
      // Todo texto externo se pinta como texto (amenaza T27)
      'vue/no-v-html': 'error',
      'vue/max-attributes-per-line': ['error', { singleline: 4 }],
    },
  },
)
