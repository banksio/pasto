<script module>
	const nativelyLoadedUrls = new Set<string>();
</script>

<script lang="ts">
	import { getCachedBlobUrl, loadAndCacheImageBlob } from '$lib/db';
	import { getApiUrl } from '$lib/auth';

	let {
		recipeId = '',
		imageUrl = null,
		alt = 'Recipe visual',
		class: className = '',
		loading = 'lazy'
	}: {
		recipeId?: string;
		imageUrl?: string | null;
		alt?: string;
		class?: string;
		loading?: 'lazy' | 'eager';
	} = $props();

	let imageKey = $derived(imageUrl || recipeId);
	let initialCache = getCachedBlobUrl(imageUrl || recipeId);
	let currentSrc = $state<string | null>(initialCache === 'error' ? null : initialCache);
	let isOffline = $state(typeof navigator !== 'undefined' ? !navigator.onLine : false);
	let hasNetError = $state(initialCache === 'error');
	
	// If it's a blob URL, it's already in memory and renders instantly.
	// If it's an external URL, only render instantly (no fade) if we've successfully loaded it natively before.
	let isLoaded = $state(
		!!currentSrc && (currentSrc.startsWith('blob:') || nativelyLoadedUrls.has(currentSrc))
	);

	let fullBaseUrl = $derived.by(() => {
		if (!imageUrl) return '';
		if (
			imageUrl.startsWith('http://') ||
			imageUrl.startsWith('https://') ||
			imageUrl.startsWith('data:')
		) {
			return imageUrl;
		}
		if (imageUrl.startsWith('/')) {
			const baseUrl = getApiUrl().replace(/\/api\/?$/, '');
			return `${baseUrl}${imageUrl}`;
		}
		return imageUrl;
	});

	let avifUrl = $derived(
		fullBaseUrl ? (fullBaseUrl.includes('.') ? fullBaseUrl : `${fullBaseUrl}.avif`) : ''
	);
	let jpgUrl = $derived(
		fullBaseUrl ? (fullBaseUrl.includes('.') ? fullBaseUrl : `${fullBaseUrl}.jpg`) : ''
	);

	$effect(() => {
		let isMounted = true;
		const key = imageKey;

		async function resolveSrc() {
			if (currentSrc || hasNetError) return;

			// Await IDB (offline-first). This will return 'error' if it fails to fetch/load.
			const blobUrl = await loadAndCacheImageBlob(key);
			
			if (isMounted) {
				if (blobUrl === 'error') {
					hasNetError = true;
					return;
				}
				if (blobUrl) {
					currentSrc = blobUrl;
					return;
				}

				// If it wasn't in IDB but didn't explicitly error, fallback to network
				if (!isOffline && fullBaseUrl) {
					currentSrc = fullBaseUrl;
				}
			}
		}

		resolveSrc();

		function updateOnlineStatus() {
			isOffline = !navigator.onLine;
		}

		window.addEventListener('online', updateOnlineStatus);
		window.addEventListener('offline', updateOnlineStatus);

		return () => {
			isMounted = false;
			window.removeEventListener('online', updateOnlineStatus);
			window.removeEventListener('offline', updateOnlineStatus);
		};
	});

	function handleImgError() {
		hasNetError = true;
	}

	function handleLoad() {
		isLoaded = true;
		if (currentSrc) nativelyLoadedUrls.add(currentSrc);
	}

	function checkComplete(node: HTMLImageElement) {
		if (node.complete && node.naturalWidth > 0) {
			isLoaded = true;
			if (currentSrc) nativelyLoadedUrls.add(currentSrc);
		}
	}
</script>

{#if currentSrc && !hasNetError}
	{#if !isLoaded}
		<div class="absolute inset-0 {className} bg-slate-200 dark:bg-zinc-800 animate-pulse rounded-[inherit]"></div>
	{/if}
	{#if currentSrc.startsWith('blob:') || currentSrc.startsWith('data:') || currentSrc.includes('.')}
		<img
			src={currentSrc}
			{alt}
			class="{className} relative z-10 transition-opacity duration-300 ease-out {isLoaded ? 'opacity-100' : 'opacity-0'}"
			{loading}
			decoding="auto"
			onerror={handleImgError}
			onload={handleLoad}
			use:checkComplete
		/>
	{:else}
		<picture>
			<source srcset={avifUrl} type="image/avif" />
			<img
				src={jpgUrl}
				{alt}
				class="{className} relative z-10 transition-opacity duration-300 ease-out {isLoaded ? 'opacity-100' : 'opacity-0'}"
				{loading}
				decoding="auto"
				onerror={handleImgError}
				onload={handleLoad}
				use:checkComplete
			/>
		</picture>
	{/if}
{:else if (isOffline || hasNetError) && fullBaseUrl}
	<div class="{className} bg-slate-200 dark:bg-zinc-800 flex items-center justify-center text-slate-400">
		<svg class="w-6 h-6 opacity-40" fill="none" stroke="currentColor" viewBox="0 0 24 24">
			<path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" />
		</svg>
	</div>
{:else}
	<div class="{className} bg-slate-200 dark:bg-zinc-800 animate-pulse"></div>
{/if}
