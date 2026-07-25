<script lang="ts">
	import { onMount } from 'svelte';
	import { fly } from 'svelte/transition';
	import { page } from '$app/stores';
	import { onNavigate } from '$app/navigation';
	import '../app.css';
	import {
		initAuth,
		login,
		logout,
		isAuthenticated,
		authLoading,
		authRefreshing,
		authError,
		loginAsGuest,
		avatarColor,
		authUser,
		getApiUrl
	} from '$lib/auth';
	import { syncStore } from '$lib/syncStore';
	import { searchQuery } from '$lib/searchStore';
	import SyncIndicator from '$lib/components/SyncIndicator.svelte';
	import { pwaInfo } from 'virtual:pwa-info';
	import pkg from '../../package.json';

	let { children } = $props();

	// Component reactive state
	let isOnline = $state(true);
	let localSearchValue = $state('');

	// Version states
	const frontendVersion = pkg.version;
	let backendVersion = $state('0.1.0');

	// PWA installation states
	let deferredPrompt = $state<any>(null); // eslint-disable-line @typescript-eslint/no-explicit-any
	let showInstallPrompt = $state(false);

	// PWA update states
	let needRefresh = $state(false);
	let updateServiceWorker: (reloadPage?: boolean) => Promise<void> = async () => {};

	// Debounce search input to keep main thread smooth
	let searchTimeout: ReturnType<typeof setTimeout> | undefined;
	function handleSearchInput(e: Event) {
		const val = (e.target as HTMLInputElement).value;
		localSearchValue = val;
		clearTimeout(searchTimeout);
		searchTimeout = setTimeout(() => {
			searchQuery.set(val);
		}, 100);
	}

	onNavigate((navigation) => {
		if (!document.startViewTransition) return;

		return new Promise((resolve) => {
			document.startViewTransition(async () => {
				resolve();
				await navigation.complete;
			});
		});
	});

	function updateConnectionStatus() {
		if (typeof navigator !== 'undefined') {
			isOnline = navigator.onLine;
		}
		if ($isAuthenticated) {
			syncStore.triggerSync();
		}
	}

	let userInitials = $derived.by(() => {
		const name = $authUser?.profile?.name || $authUser?.profile?.email || 'G';
		const parts = name.split(/[\s@._-]/).filter(Boolean);
		if (parts.length >= 2) {
			return (parts[0][0] + parts[1][0]).toUpperCase();
		}
		return parts[0] ? parts[0].slice(0, 2).toUpperCase() : 'G';
	});

	let isHomePage = $derived($page.url.pathname === '/');

	async function installPWA() {
		if (!deferredPrompt) return;
		deferredPrompt.prompt();
		const { outcome } = await deferredPrompt.userChoice;
		console.log(`User response to install prompt: ${outcome}`);
		deferredPrompt = null;
		showInstallPrompt = false;
	}

	onMount(() => {
		if (typeof navigator !== 'undefined') {
			isOnline = navigator.onLine;
		}

		window.addEventListener('online', updateConnectionStatus, { passive: true });
		window.addEventListener('offline', updateConnectionStatus, { passive: true });

		if (pwaInfo) {
			import('virtual:pwa-register/svelte').then(({ useRegisterSW }) => {
				const { needRefresh: storeNeedRefresh, updateServiceWorker: usw } = useRegisterSW({
					onRegisteredSW(swUrl: string) {
						console.log(`Service Worker registered: ${swUrl}`);
					},
					onRegisterError(error: unknown) {
						console.error('Service Worker registration error:', error);
					}
				});

				storeNeedRefresh.subscribe((value: boolean) => {
					needRefresh = value;
				});
				updateServiceWorker = usw;
			});
		}

		const handleBeforeInstallPrompt = (e: Event) => {
			e.preventDefault();
			deferredPrompt = e;
			showInstallPrompt = true;
		};

		window.addEventListener('beforeinstallprompt', handleBeforeInstallPrompt);

		window.addEventListener('appinstalled', () => {
			deferredPrompt = null;
			showInstallPrompt = false;
			console.log('PWA was installed');
		});

		initAuth().then(() => {
			if ($isAuthenticated) {
				syncStore.triggerSync();
			}
		});

		fetch(`${getApiUrl()}/v1/version`)
			.then((res) => (res.ok ? res.json() : Promise.reject('Failed to fetch')))
			.then((data) => {
				backendVersion = data.version;
			})
			.catch((err) => {
				console.warn('Could not retrieve backend version:', err);
			});

		return () => {
			window.removeEventListener('online', updateConnectionStatus);
			window.removeEventListener('offline', updateConnectionStatus);
			window.removeEventListener('beforeinstallprompt', handleBeforeInstallPrompt);
		};
	});
</script>

<svelte:head>
	<title>Recipes</title>
	<meta name="description" content="Your offline-first recipe and cookbook companion" />
	<link rel="preconnect" href="https://fonts.googleapis.com" />
	<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin="" />
	<link
		href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Playfair+Display:ital,wght@0,600;0,700;0,800;1,600;1,700&display=swap"
		rel="stylesheet"
	/>
	<!-- eslint-disable-next-line svelte/no-at-html-tags -->
	{@html pwaInfo ? pwaInfo.webManifest.linkTag : ''}
</svelte:head>

<!-- Subtle, non-intrusive ambient background refresh indicator line at top of viewport -->
{#if $syncStore.status === 'syncing' || $authRefreshing}
	<div class="fixed top-0 left-0 right-0 h-0.5 bg-teal-200/40 dark:bg-teal-900/40 z-[100] overflow-hidden pointer-events-none">
		<div class="h-full bg-[#147A73] dark:bg-teal-400 w-full animate-refresh-pulse origin-left"></div>
	</div>
{/if}

{#if $page.url.pathname === '/callback'}
	<main class="min-h-screen animate-fade-in bg-[#FCFAF7]">
		{@render children()}
	</main>
{:else if !$isAuthenticated && !$authLoading}
	<div
		class="fixed inset-0 flex items-center justify-center bg-[#147A73] p-4 z-50 overflow-y-auto transition-colors duration-300 gpu-layer"
	>
		<div
			class="bg-white dark:bg-zinc-800 max-w-md w-full rounded-3xl shadow-2xl border border-white/10 p-8 md:p-10 flex flex-col items-center text-center will-change-transform"
		>
			<div
				class="w-20 h-20 bg-[#147A73] text-white rounded-2xl flex items-center justify-center font-serif text-4xl font-bold shadow-lg mb-6 active:scale-95 transition-transform"
			>
				P
			</div>
			<h1 class="font-serif text-4xl font-bold text-slate-900 dark:text-white mb-2">PASTO</h1>
			<p class="text-[#147A73] font-bold text-xs tracking-widest uppercase mb-6">
				Cookbook Companion
			</p>

			{#if $authError}
				<div
					class="w-full mb-6 p-4 bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800/60 rounded-2xl text-left flex flex-col gap-2"
				>
					<div class="flex items-center gap-2 text-amber-800 dark:text-amber-300 font-semibold text-xs">
						<svg class="w-4 h-4 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
						</svg>
						<span>Connection Notice</span>
					</div>
					<p class="text-amber-700 dark:text-amber-400 text-xs leading-relaxed">
						{$authError}
					</p>
					<button
						onclick={initAuth}
						class="mt-1 self-start px-3 py-1 bg-amber-600 hover:bg-amber-700 text-white rounded-lg text-xs font-medium transition-colors cursor-pointer active:scale-95"
					>
						Retry Connection
					</button>
				</div>
			{/if}

			<p class="text-slate-600 dark:text-slate-300 text-sm leading-relaxed mb-8">
				An elegant, offline-first cookbook for organizing and accessing your favorite recipes.
				Features passkey security and seamless cloud synchronization.
			</p>

			<button
				onclick={login}
				class="w-full py-3.5 px-6 bg-[#147A73] hover:bg-[#0f5c57] text-white font-semibold rounded-xl shadow-lg hover:shadow-xl active:scale-[0.98] transition-all duration-150 flex items-center justify-center gap-3 cursor-pointer"
			>
				<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M11 16l-4-4m0 0l4-4m-4 4h14m-5 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h7a3 3 0 013 3v1"
					/>
				</svg>
				Sign In with Pocket ID
			</button>

			<button
				onclick={loginAsGuest}
				class="w-full mt-3 py-3.5 px-6 bg-slate-100 dark:bg-zinc-700 hover:bg-slate-200 dark:hover:bg-zinc-600 text-slate-700 dark:text-slate-200 font-semibold rounded-xl border border-slate-200 dark:border-zinc-600 active:scale-[0.98] transition-all duration-150 flex items-center justify-center gap-3 cursor-pointer"
			>
				<svg class="w-5 h-5 text-slate-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z"
					/>
				</svg>
				Enter as Guest (Demo Mode)
			</button>

			<div
				class="mt-8 text-[11px] font-medium text-slate-400 dark:text-slate-500 select-none tracking-wider"
			>
				v{frontendVersion} • b{backendVersion}
			</div>
		</div>
	</div>
{:else}
	<header
		style="view-transition-name: header-bg;"
		class="absolute top-0 left-0 right-0 z-40 bg-white/80 dark:bg-zinc-900/80 backdrop-blur-md border-b border-slate-200/50 dark:border-zinc-700/40 rounded-b-[24px] shadow-sm transition-colors duration-300 gpu-layer"
	>
		<div style="view-transition-name: main-header;" class="max-w-7xl mx-auto px-6 sm:px-8 h-16 flex items-center justify-between">
			<!-- Mobile Variant Header Elements -->
			<div class="flex items-center justify-between w-full md:hidden">
				<a
					href="/"
					data-sveltekit-preload-data="hover"
					data-sveltekit-preload-code="hover"
					class="font-serif text-[26px] font-extrabold tracking-tight text-[#147A73] select-none active:opacity-80 transition-opacity"
				>
					PASTO
				</a>

				<div class="flex items-center gap-3">
					<SyncIndicator />

					{#if showInstallPrompt}
						<button
							onclick={installPWA}
							class="p-1 text-[#147A73] dark:text-teal-400 hover:text-[#0f5c57] dark:hover:text-teal-300 active:scale-95 transition-transform"
							aria-label="Install App"
							title="Install App"
						>
							<svg class="w-5.5 h-5.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path
									stroke-linecap="round"
									stroke-linejoin="round"
									stroke-width="2"
									d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"
								/>
							</svg>
						</button>
					{/if}

					<a
						href="/recipe/new"
						data-sveltekit-preload-data="hover"
						data-sveltekit-preload-code="hover"
						class="w-7 h-7 bg-[#147A73] hover:bg-[#0f5c57] text-white rounded-full flex items-center justify-center shadow-sm active:scale-95 transition-transform"
						aria-label="New Recipe"
						title="New Recipe"
					>
						<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2.5"
								d="M12 4v16m8-8H4"
							/>
						</svg>
					</a>

					<button onclick={logout} class="focus:outline-none" title="Sign Out">
						<div
							class="w-8 h-8 rounded-full flex items-center justify-center text-white font-bold text-xs shadow-sm hover:scale-105 active:scale-95 transition-transform"
							style="background-color: {$avatarColor}"
						>
							{userInitials}
						</div>
					</button>
				</div>
			</div>

			<!-- Desktop Variant Header Elements (md and up) -->
			<div class="hidden md:flex items-center justify-between w-full">
				<a
					href="/"
					data-sveltekit-preload-data="hover"
					data-sveltekit-preload-code="hover"
					class="font-serif text-3xl font-extrabold tracking-tight text-[#147A73] select-none active:opacity-80 transition-opacity"
				>
					PASTO
				</a>

				<div class="flex items-center gap-4">
					<SyncIndicator />

					{#if showInstallPrompt}
						<button
							onclick={installPWA}
							class="py-1.5 px-4 bg-[#147A73] hover:bg-[#0f5c57] text-white font-medium text-xs rounded-full shadow-sm hover:shadow active:scale-95 transition-all flex items-center gap-2 cursor-pointer border border-[#147A73] dark:border-teal-500/20"
							title="Install Pasto App"
						>
							<svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path
									stroke-linecap="round"
									stroke-linejoin="round"
									stroke-width="2"
									d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"
								/>
							</svg>
							Install App
						</button>
					{/if}

					<div class="relative w-48 lg:w-64">
						<input
							type="text"
							placeholder="Search recipes..."
							value={localSearchValue}
							oninput={handleSearchInput}
							class="w-full bg-white/60 dark:bg-zinc-800/60 border border-white/40 dark:border-zinc-700/40 text-slate-700 dark:text-slate-200 placeholder-slate-400 rounded-full py-1.5 pl-4 pr-10 text-sm focus:outline-none focus:ring-2 focus:ring-[#147A73]/30 transition-all"
						/>
						<div
							class="absolute inset-y-0 right-0 pr-3.5 flex items-center pointer-events-none text-slate-400"
						>
							<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path
									stroke-linecap="round"
									stroke-linejoin="round"
									stroke-width="2.5"
									d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"
								/>
							</svg>
						</div>
					</div>

					<a
						href="/recipe/new"
						data-sveltekit-preload-data="hover"
						data-sveltekit-preload-code="hover"
						class="py-1.5 px-4 bg-[#147A73] hover:bg-[#0f5c57] text-white font-medium text-sm rounded-full shadow-sm hover:shadow active:scale-95 transition-all flex items-center gap-2 cursor-pointer border border-[#147A73]"
					>
						<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2.5"
								d="M12 4v16m8-8H4"
							/>
						</svg>
						<span>New Recipe</span>
					</a>

					<button onclick={logout} class="focus:outline-none" title="Sign Out">
						<div
							class="w-9 h-9 rounded-full flex items-center justify-center text-white font-bold text-sm shadow-sm hover:scale-105 active:scale-95 transition-transform"
							style="background-color: {$avatarColor}"
						>
							{userInitials}
						</div>
					</button>
				</div>
			</div>
		</div>
	</header>

	<main
		style="view-transition-name: main-content;"
		class="min-h-[calc(100vh-4rem)] flex flex-col bg-[#FCFAF7] dark:bg-zinc-900 transition-colors duration-300 {isHomePage
			? ''
			: 'pt-16'}"
	>
		<div class="flex-grow">
			{@render children()}
		</div>
		<footer
			class="py-6 text-center text-xs text-slate-400 dark:text-slate-500 border-t border-slate-100/50 dark:border-zinc-800/60 select-none"
		>
			v{frontendVersion} • b{backendVersion}
		</footer>
	</main>

	<div class="fixed bottom-6 right-6 flex flex-col gap-3 z-50">
		{#if needRefresh}
			<div
				class="bg-[#147A73] border border-teal-600 text-white rounded-full p-2 pl-4 text-xs font-semibold flex items-center gap-4 shadow-xl animate-slide-up"
			>
				<span class="flex items-center gap-2">
					<svg class="w-4 h-4 animate-bounce" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12" />
					</svg>
					Update Available
				</span>
				<div class="flex items-center gap-1">
					<button
						onclick={() => updateServiceWorker(true)}
						class="bg-white text-[#147A73] px-3 py-1.5 rounded-full hover:bg-teal-50 transition-colors shadow-sm active:scale-95 cursor-pointer"
					>
						Refresh
					</button>
					<button
						onclick={() => (needRefresh = false)}
						class="px-2 py-1.5 text-teal-100 hover:text-white transition-colors cursor-pointer"
						aria-label="Dismiss"
					>
						<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M6 18L18 6M6 6l12 12" />
						</svg>
					</button>
				</div>
			</div>
		{/if}

		{#if $authRefreshing}
			<div
				class="bg-blue-50 border border-blue-200 dark:bg-zinc-950/90 dark:border-blue-900/80 text-blue-800 dark:text-blue-300 rounded-full px-4 py-2.5 text-xs font-semibold flex items-center gap-2.5 shadow-lg animate-slide-up"
			>
				<div
					class="w-3.5 h-3.5 border-2 border-blue-600/30 border-t-blue-600 dark:border-blue-400/30 dark:border-t-blue-400 rounded-full animate-spin"
				></div>
				<span>Refreshing session...</span>
			</div>
		{/if}
	</div>

	{#if showInstallPrompt}
		<div
			transition:fly={{ y: 30, duration: 400 }}
			class="fixed bottom-6 left-6 right-6 md:right-auto md:max-w-sm bg-white/80 dark:bg-zinc-800/80 backdrop-blur-md border border-white/20 dark:border-zinc-700/40 p-5 rounded-3xl shadow-2xl flex flex-col gap-4 z-50 transition-colors duration-300"
		>
			<div class="flex items-start gap-4">
				<div
					class="w-12 h-12 shrink-0 bg-[#147A73] text-white rounded-xl flex items-center justify-center font-serif text-2xl font-bold shadow-md"
				>
					P
				</div>
				<div class="flex flex-col gap-1">
					<h3 class="font-serif font-bold text-lg text-slate-900 dark:text-white leading-tight">
						Install Pasto
					</h3>
					<p class="text-slate-600 dark:text-slate-300 text-xs leading-relaxed">
						Add Pasto to your home screen for quick offline access and seamless cookbook syncing.
					</p>
				</div>
			</div>
			<div class="flex items-center justify-end gap-3 font-semibold text-xs">
				<button
					onclick={() => (showInstallPrompt = false)}
					class="px-4 py-2 text-slate-550 dark:text-slate-400 hover:text-slate-800 dark:hover:text-white transition-colors cursor-pointer"
				>
					Not Now
				</button>
				<button
					onclick={installPWA}
					class="px-5 py-2.5 bg-[#147A73] hover:bg-[#0f5c57] text-white rounded-xl shadow-md hover:shadow-lg transition-all active:scale-[0.98] cursor-pointer"
				>
					Install
				</button>
			</div>
		</div>
	{/if}
{/if}
