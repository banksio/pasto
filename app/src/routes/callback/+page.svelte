<script lang="ts">
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { handleCallback } from '$lib/auth';

	let errorMsg = $state('');

	onMount(async () => {
		try {
			// Process login exchange
			await handleCallback();
			// Redirect back to landing recipes list
			goto('/');
		} catch (err) {
			console.error('Authentication callback processing failed:', err);
			errorMsg = 'Failed to process authentication callback. Please try again.';
			setTimeout(() => {
				goto('/');
			}, 3000);
		}
	});
</script>

<div class="flex items-center justify-center min-h-[60vh] p-4">
	{#if errorMsg}
		<div
			class="bg-white dark:bg-zinc-800 border border-slate-200 dark:border-zinc-700/80 p-8 rounded-3xl shadow-lg max-w-sm w-full text-center flex flex-col items-center animate-scale-in"
		>
			<div
				class="w-16 h-16 rounded-full bg-red-50 dark:bg-red-950/20 text-red-500 flex items-center justify-center mb-4"
			>
				<svg class="w-8 h-8" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
					/>
				</svg>
			</div>
			<p class="text-sm font-bold text-red-650 dark:text-red-400 mb-2">{errorMsg}</p>
			<p class="text-xs text-slate-500 dark:text-slate-400">Redirecting to homepage...</p>
		</div>
	{:else}
		<div
			class="bg-white dark:bg-zinc-800 border border-slate-200 dark:border-zinc-700/80 p-8 rounded-3xl shadow-lg max-w-sm w-full text-center flex flex-col items-center animate-scale-in"
		>
			<div
				class="w-12 h-12 border-4 border-teal-100 border-t-[#0d9488] rounded-full animate-spin mb-4"
			></div>
			<p class="text-sm font-semibold text-slate-800 dark:text-slate-200">
				Completing secure login, please wait...
			</p>
		</div>
	{/if}
</div>
