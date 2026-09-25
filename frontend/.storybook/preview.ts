import { setup, type Preview } from '@storybook/vue3-vite'
import { createMemoryHistory, createRouter } from 'vue-router'

// Same fonts and tokens as the application, so stories look like the real screens
import '@fontsource-variable/inter'
import '@fontsource-variable/plus-jakarta-sans'
import '@fontsource-variable/playfair-display'
import '../src/shared/assets/style.css'

// BaseLink renders RouterLink for internal routes
const router = createRouter({
  history: createMemoryHistory(),
  routes: [{ path: '/:pathMatch(.*)*', component: { render: () => null } }],
})

setup((app) => {
  app.use(router)
})

const preview: Preview = {
  parameters: {
    layout: 'centered',
    a11y: { test: 'error' },
  },
}

export default preview
