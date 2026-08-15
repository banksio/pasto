<script module>
	import { SvelteSet } from 'svelte/reactivity';
	const nativelyLoadedUrls = new SvelteSet<string>();
</script>

<script lang="ts">
	import { getCachedBlobUrl, loadAndCacheImageBlob } from '$lib/db';
	import { getApiUrl } from '$lib/auth';

	let {
		recipeId = '',
		imageUrl = null,
		thumbnailUrl = null,
		imageThumbnail = null,
		alt = 'Recipe visual',
		class: className = '',
		loading = 'lazy',
		isThumb = false
	}: {
		recipeId?: string;
		imageUrl?: string | null;
		thumbnailUrl?: string | null;
		imageThumbnail?: string | null;
		alt?: string;
		class?: string;
		loading?: 'lazy' | 'eager';
		isThumb?: boolean;
	} = $props();

	// Primary key identifier for local storage / memory caching
	let imageKey = $derived(imageUrl || thumbnailUrl || recipeId);

	// Synchronous micro-LQIP / memory-cached source for instant Frame-0 paint
	let lqipSrc = $derived.by(() => {
		if (imageThumbnail && imageThumbnail.startsWith('data:')) {
			return imageThumbnail;
		}
		const cached = getCachedBlobUrl(imageUrl || recipeId);
		if (cached && cached !== 'error') {
			return cached;
		}
		const thumbCached = getCachedBlobUrl(thumbnailUrl);
		if (thumbCached && thumbCached !== 'error') {
			return thumbCached;
		}
		return null;
	});

	// Full resolved high-resolution / thumbnail URL
	let fullBaseUrl = $derived.by(() => {
		const target = isThumb && thumbnailUrl ? thumbnailUrl : imageUrl || thumbnailUrl;
		if (!target) return '';
		if (
			target.startsWith('http://') ||
			target.startsWith('https://') ||
			target.startsWith('data:') ||
			target.startsWith('blob:')
		) {
			return target;
		}
		if (target.startsWith('/')) {
			const baseUrl = getApiUrl().replace(/\/api\/?$/, '');
			return `${baseUrl}${target}`;
		}
		return target;
	});

	let avifUrl = $derived.by(() => {
		if (!fullBaseUrl) return '';
		if (fullBaseUrl.startsWith('data:') || fullBaseUrl.startsWith('blob:')) return '';
		return fullBaseUrl.includes('.') ? fullBaseUrl : `${fullBaseUrl}.avif`;
	});

	let jpgUrl = $derived.by(() => {
		if (!fullBaseUrl) return '';
		if (fullBaseUrl.startsWith('data:') || fullBaseUrl.startsWith('blob:')) return fullBaseUrl;
		return fullBaseUrl.includes('.') ? fullBaseUrl : `${fullBaseUrl}.jpg`;
	});

	let localBlobUrl = $state<string | null>(null);
	let isOffline = $state(typeof navigator !== 'undefined' ? !navigator.onLine : false);
	let hasNetError = $state(false);
	let isHighResLoaded = $state(false);

	// Reactive check if the image was already loaded natively in this browser session
	$effect(() => {
		const src = fullBaseUrl;
		if (
			src &&
			(nativelyLoadedUrls.has(src) || src.startsWith('data:') || src.startsWith('blob:'))
		) {
			isHighResLoaded = true;
		}
	});

	// Background hydration from local IndexedDB cache if needed
	$effect(() => {
		let isMounted = true;
		const key = imageKey;

		async function resolveLocalBlob() {
			if (!key || localBlobUrl || isHighResLoaded) return;
			const blobUrl = await loadAndCacheImageBlob(key);
			if (isMounted) {
				if (blobUrl === 'error') {
					hasNetError = true;
				} else if (blobUrl) {
					localBlobUrl = blobUrl;
				}
			}
		}

		resolveLocalBlob();

		function updateOnlineStatus() {
			isOffline = !navigator.onLine;
		}

		window.addEventListener('online', updateOnlineStatus, { passive: true });
		window.addEventListener('offline', updateOnlineStatus, { passive: true });

		return () => {
			isMounted = false;
			window.removeEventListener('online', updateOnlineStatus);
			window.removeEventListener('offline', updateOnlineStatus);
		};
	});

	function handleLoad() {
		isHighResLoaded = true;
		if (fullBaseUrl) nativelyLoadedUrls.add(fullBaseUrl);
	}

	function handleImgError() {
		if (isOffline || !localBlobUrl) {
			hasNetError = true;
		}
	}

	function checkComplete(node: HTMLImageElement) {
		if (node.complete && node.naturalWidth > 0) {
			isHighResLoaded = true;
			if (fullBaseUrl) nativelyLoadedUrls.add(fullBaseUrl);
		}
	}
</script>

<div class="relative overflow-hidden rounded-[inherit] w-full h-full {className}">
	<!-- Layer 1: Frame 0 Instant LQIP / Memory Thumbnail Placeholder -->
	{#if (lqipSrc || localBlobUrl) && !isHighResLoaded}
		<img
			src={lqipSrc || localBlobUrl}
			{alt}
			class="absolute inset-0 w-full h-full object-cover scale-105 blur-[6px] transition-opacity duration-300 z-0 pointer-events-none"
			aria-hidden="true"
		/>
	{:else if !isHighResLoaded && !hasNetError}
		<div
			class="absolute inset-0 w-full h-full bg-slate-200 dark:bg-zinc-800 animate-pulse z-0"
		></div>
	{/if}

	<!-- Layer 2: High-Resolution / Optimized Image -->
	{#if localBlobUrl}
		<img
			src={localBlobUrl}
			{alt}
			class="w-full h-full object-cover relative z-10 transition-opacity duration-300 ease-out {isHighResLoaded
				? 'opacity-100'
				: lqipSrc
					? 'opacity-90'
					: 'opacity-0'}"
			{loading}
			decoding="async"
			onerror={handleImgError}
			onload={handleLoad}
			use:checkComplete
		/>
	{:else if fullBaseUrl && !hasNetError}
		{#if fullBaseUrl.startsWith('data:') || fullBaseUrl.startsWith('blob:') || fullBaseUrl.includes('.')}
			<img
				src={fullBaseUrl}
				{alt}
				class="w-full h-full object-cover relative z-10 transition-opacity duration-300 ease-out {isHighResLoaded
					? 'opacity-100'
					: 'opacity-0'}"
				{loading}
				decoding="async"
				onerror={handleImgError}
				onload={handleLoad}
				use:checkComplete
			/>
		{:else}
			<picture class="w-full h-full">
				{#if avifUrl}
					<source srcset={avifUrl} type="image/avif" />
				{/if}
				<img
					src={jpgUrl}
					{alt}
					class="w-full h-full object-cover relative z-10 transition-opacity duration-300 ease-out {isHighResLoaded
						? 'opacity-100'
						: 'opacity-0'}"
					{loading}
					decoding="async"
					onerror={handleImgError}
					onload={handleLoad}
					use:checkComplete
				/>
			</picture>
		{/if}
	{:else if (isOffline || hasNetError) && fullBaseUrl}
		<div
			class="w-full h-full bg-slate-200 dark:bg-zinc-800 flex items-center justify-center text-slate-400"
		>
			<svg class="w-6 h-6 opacity-40" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path
					stroke-linecap="round"
					stroke-linejoin="round"
					stroke-width="1.5"
					d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z"
				/>
			</svg>
		</div>
	{:else}
		<div class="w-full h-full bg-slate-200 dark:bg-zinc-800 animate-pulse"></div>
	{/if}
</div>
