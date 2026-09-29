// Minimal on purpose (UI-02 revision 2): parsers for Vue and TypeScript plus the
// architecture rules. General style rules are out of scope for now.
import { defineConfigWithVueTs, vueTsConfigs } from '@vue/eslint-config-typescript'
import pluginVue from 'eslint-plugin-vue'

export default defineConfigWithVueTs(
  { ignores: ['dist/**', 'storybook-static/**', 'node_modules/**'] },
  pluginVue.configs['flat/base'],
  vueTsConfigs.base,
  {
    // reka-ui stays behind the Base* components (UI-02 R2)
    files: ['src/**/*.{ts,vue}'],
    ignores: ['src/shared/components/**'],
    rules: {
      'no-restricted-imports': [
        'error',
        {
          paths: [
            {
              name: 'reka-ui',
              message: 'Use the Base* components from @/shared/components (Spec UI-02, R2).',
            },
          ],
        },
      ],
    },
  },
)
