import adapter from '@sveltejs/adapter-static';
import { sveltekit } from '@sveltejs/kit/vite';
import { SvelteKitPWA } from '@vite-pwa/sveltekit';
import { defineConfig } from 'vite';
import tailwindcss from '@tailwindcss/vite';

export default defineConfig({
	plugins: [
		tailwindcss(),
		sveltekit({
			compilerOptions: {
				// Force runes mode for the project, except for libraries. Can be removed in svelte 6.
				runes: ({ filename }) =>
					filename.split(/[/\\]/).includes('node_modules') ? undefined : true
			},
			// Configure static adapter for Single Page Application (SPA) mode
			adapter: adapter({
				pages: 'build',
				assets: 'build',
				fallback: 'index.html', // Redirects all routes to index.html for client-side routing
				precompress: false,
				strict: true
			})
		}),
		SvelteKitPWA({
			registerType: 'prompt',
			devOptions: {
				enabled: true,
				type: 'module'
			},
			manifest: {
				name: 'Pasto',
				short_name: 'Pasto',
				description: 'Your offline-first recipe and cookbook companion',
				theme_color: '#147A73', // Teal background color matching branding
				background_color: '#ffffff',
				display: 'standalone',
				orientation: 'portrait',
				icons: [
					{
						src: 'favicon.svg',
						sizes: 'any',
						type: 'image/svg+xml',
						purpose: 'any'
					},
					{
						src: 'favicon.svg',
						sizes: 'any',
						type: 'image/svg+xml',
						purpose: 'maskable'
					}
				]
			},
			workbox: {
				globPatterns: [
					'client/**/*.{js,css,ico,png,svg,webp,webmanifest}',
					'prerendered/**/*.html'
				],
				additionalManifestEntries: [{ url: '/', revision: Date.now().toString() }],
				navigateFallback: '/', // Serves the app shell for all routes when offline
				cleanupOutdatedCaches: true
			},
			kit: {
				includeVersionFile: true
			}
		})
	]
});
