import { globalIgnores } from 'eslint/config'
import { defineConfigWithVueTs, vueTsConfigs } from '@vue/eslint-config-typescript'
import pluginVue from 'eslint-plugin-vue'
import skipFormatting from '@vue/eslint-config-prettier/skip-formatting'

export default defineConfigWithVueTs(
  {
    name: 'app/files-to-lint',
    files: ['**/*.{vue,ts,mts,tsx}']
  },
  globalIgnores(['dist/**', 'build/**', 'application/**', '.venv/**', 'docs/**', 'playwright-report/**', 'test-results/**']),
  ...pluginVue.configs['flat/essential'],
  vueTsConfigs.recommended,
  {
    // 既存コードに合わせた設定。動作には影響しないため、エラーにはしない
    rules: {
      '@typescript-eslint/no-explicit-any': 'off',
      '@typescript-eslint/no-unused-vars': ['warn', { caughtErrors: 'none' }],
      '@typescript-eslint/no-wrapper-object-types': 'warn',
      'prefer-const': 'warn'
    }
  },
  skipFormatting
)
