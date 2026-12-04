import { defineAppConfig } from 'likec4/config';

export default defineAppConfig({
  workspace: './examples/standard-theme',
  theme: 'dark',
  customization: './examples/standard-theme/customization.tsx',
  server: { host: '127.0.0.1' },
});
