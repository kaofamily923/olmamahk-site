import { defineConfig } from 'astro/config';

export default defineConfig({
  site: 'https://tofu.olmamahk.com',
  output: 'static',
  trailingSlash: 'ignore',
  build: {
    assets: '_assets',
  },
});
