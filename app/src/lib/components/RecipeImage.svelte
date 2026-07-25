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
	let offlineBlobUrl = $state<string | null>(getCachedBlobUrl(imageUrl || recipeId));
	let isOffline = $state(typeof navigator !== 'undefined' ? !navigator.onLine : false);
	let hasNetError = $state(false);
	let isLoaded = $state(!!getCachedBlobUrl(imageUrl || recipeId));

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
		const currentKey = imageKey;

		function updateOnlineStatus() {
			isOffline = !navigator.onLine;
		}

		window.addEventListener('online', updateOnlineStatus);
		window.addEventListener('offline', updateOnlineStatus);

		async function checkCache() {
			if (!currentKey) return;
			const syncCached = getCachedBlobUrl(currentKey);
			if (syncCached) {
				if (isMounted) {
					offlineBlobUrl = syncCached;
					isLoaded = true;
				}
				return;
			}
			const loaded = await loadAndCacheImageBlob(currentKey);
			if (loaded && isMounted) {
				offlineBlobUrl = loaded;
				isLoaded = true;
			}
		}

		checkCache();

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
	}
</script>

{#if !isOffline && !hasNetError && fullBaseUrl}
	{#if fullBaseUrl.startsWith('data:') || fullBaseUrl.includes('.')}
		<img
			src={fullBaseUrl}
			{alt}
			class="{className} transition-opacity duration-150 {isLoaded ? 'opacity-100' : 'opacity-90'}"
			{loading}
			decoding="auto"
			onerror={handleImgError}
			onload={handleLoad}
		/>
	{:else}
		<picture>
			<source srcset={avifUrl} type="image/avif" />
			<img
				src={jpgUrl}
				{alt}
				class="{className} transition-opacity duration-150 {isLoaded ? 'opacity-100' : 'opacity-90'}"
				{loading}
				decoding="auto"
				onerror={handleImgError}
				onload={handleLoad}
			/>
		</picture>
	{/if}
{:else if offlineBlobUrl}
	<img
		src={offlineBlobUrl}
		{alt}
		class="{className} transition-opacity duration-150 {isLoaded ? 'opacity-100' : 'opacity-90'}"
		{loading}
		decoding="auto"
		onload={handleLoad}
	/>
{:else if (isOffline || hasNetError) && fullBaseUrl}
	<div class="{className} bg-slate-200 dark:bg-zinc-800 flex items-center justify-center text-slate-400">
		<svg class="w-6 h-6 opacity-40" fill="none" stroke="currentColor" viewBox="0 0 24 24">
			<path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" />
		</svg>
	</div>
{/if}
