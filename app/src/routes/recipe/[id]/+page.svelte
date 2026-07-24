<script lang="ts">
	import { onMount } from 'svelte';
	import { page } from '$app/stores';
	import { goto } from '$app/navigation';
	import { isAuthenticated, getAccessToken, getApiUrl } from '$lib/auth';
	import { getLocalRecipe, deleteLocalRecipe, fetchRemotePublicRecipe, saveLocalRecipe, type Recipe } from '$lib/db';
	import { formatIngredientDisplay } from '$lib/ingredients';
	import ServingsScaler from '$lib/components/ServingsScaler.svelte';
	import RecipeImage from '$lib/components/RecipeImage.svelte';

	const id = $page.params.id as string;

	let recipe = $state<Recipe | null>(null);
	let isLoading = $state(true);
	let isDeleting = $state(false);
	let isOnline = $state(true);
	let error = $state('');
	let showShareToast = $state(false);
	let isTogglingPublic = $state(false);
	let isImporting = $state(false);
	let isImported = $state(false);

	let targetServings = $state<number>(2);
	let scaleFactor = $derived(recipe ? targetServings / (recipe.servings || 2) : 1);

	// Track checked ingredients
	let checkedIngredients = $state<Set<number>>(new Set());

	function toggleIngredient(index: number) {
		const next = new Set(checkedIngredients);
		if (next.has(index)) {
			next.delete(index);
		} else {
			next.add(index);
		}
		checkedIngredients = next;
	}

	async function loadRecipe() {
		error = '';
		try {
			// Cache-first: Load from IndexedDB instantly
			const local = await getLocalRecipe(id);
			if (local) {
				recipe = local;
				targetServings = local.servings || 2;
				isLoading = false;
			}

			// If not in cache and online, try fetching remote public recipe
			if (!local && navigator.onLine) {
				const remote = await fetchRemotePublicRecipe(id);
				if (remote) {
					recipe = remote;
					targetServings = remote.servings || 2;
				} else {
					error = 'Recipe not found or you do not have permission to access it.';
				}
			} else if (!local) {
				error = 'Recipe not found or you do not have permission to access it.';
			}
		} catch (err) {
			if (!recipe) error = 'Failed to load recipe details.';
			console.error(err);
		} finally {
			isLoading = false;
		}
	}

	async function togglePublicStatus() {
		if (!recipe) return;
		isTogglingPublic = true;
		const originalRecipe = recipe;
		const newStatus = !recipe.is_public;
		const updatedRecipe: Recipe = { ...recipe, is_public: newStatus, updated_at: new Date().toISOString() };

		// Optimistic UI update
		recipe = updatedRecipe;

		try {
			await saveLocalRecipe(updatedRecipe);

			const isGuest =
				typeof window !== 'undefined' && localStorage.getItem('pasto_guest_mode') === 'true';
			if (isOnline && $isAuthenticated && !isGuest) {
				const token = await getAccessToken();
				if (token) {
					fetch(`${getApiUrl()}/v1/recipes/${id}`, {
						method: 'PUT',
						headers: {
							'Content-Type': 'application/json',
							Authorization: `Bearer ${token}`
						},
						body: JSON.stringify({ is_public: newStatus })
					}).catch((err) => console.warn('Background public status sync error:', err));
				}
			}
		} catch (err) {
			console.error('Failed to toggle public visibility:', err);
			recipe = originalRecipe; // Rollback on error
		} finally {
			isTogglingPublic = false;
		}
	}

	async function handleShare() {
		if (typeof window === 'undefined') return;
		const shareUrl = window.location.href;

		if (navigator.share) {
			try {
				await navigator.share({
					title: recipe?.title || 'Recipe',
					text: recipe?.description || `Check out this recipe: ${recipe?.title}`,
					url: shareUrl
				});
				return;
			} catch (err) {
				if ((err as Error).name === 'AbortError') return;
				console.warn('Web Share API failed, falling back to clipboard:', err);
			}
		}

		if (navigator.clipboard && navigator.clipboard.writeText) {
			try {
				await navigator.clipboard.writeText(shareUrl);
				showShareToast = true;
				setTimeout(() => (showShareToast = false), 3000);
			} catch (err) {
				console.error('Clipboard write failed:', err);
				alert(`Share this recipe link:\n${shareUrl}`);
			}
		} else {
			alert(`Share this recipe link:\n${shareUrl}`);
		}
	}

	async function handleImportRecipe() {
		if (!recipe) return;
		isImporting = true;
		try {
			const importedRecipe: Recipe = {
				...recipe,
				id: crypto.randomUUID(),
				is_public: false,
				created_at: new Date().toISOString(),
				updated_at: new Date().toISOString()
			};
			await saveLocalRecipe(importedRecipe);
			isImported = true;
		} catch (err) {
			console.error('Failed to save recipe to library:', err);
		} finally {
			isImporting = false;
		}
	}

	async function handleDelete() {
		if (!recipe || !confirm('Are you sure you want to delete this recipe?')) return;

		isDeleting = true;
		const recipeIdToDelete = id;

		// Optimistic local deletion & immediate navigation
		try {
			await deleteLocalRecipe(recipeIdToDelete);
			goto('/');

			// Background server deletion
			const isGuest =
				typeof window !== 'undefined' && localStorage.getItem('pasto_guest_mode') === 'true';
			if (isOnline && $isAuthenticated && !isGuest) {
				getAccessToken().then((token) => {
					if (token) {
						fetch(`${getApiUrl()}/v1/recipes/${recipeIdToDelete}`, {
							method: 'DELETE',
							headers: { Authorization: `Bearer ${token}` }
						}).catch((err) => console.warn('Background delete failed:', err));
					}
				});
			}
		} catch (err) {
			console.error('Deletion failed:', err);
			alert('Failed to delete recipe. Please try again.');
			isDeleting = false;
		}
	}

	onMount(() => {
		isOnline = navigator.onLine;
		const setOnline = () => (isOnline = true);
		const setOffline = () => (isOnline = false);

		window.addEventListener('online', setOnline, { passive: true });
		window.addEventListener('offline', setOffline, { passive: true });

		loadRecipe();

		return () => {
			window.removeEventListener('online', setOnline);
			window.removeEventListener('offline', setOffline);
		};
	});
</script>

<svelte:head>
	<title>{recipe ? recipe.title : 'Recipe'}</title>
</svelte:head>

{#if isLoading}
	<div class="flex items-center justify-center min-h-[60vh]">
		<div
			class="w-8 h-8 border-[3px] border-teal-100 border-t-[#147A73] rounded-full animate-spin"
		></div>
	</div>
{:else if error || !recipe}
	<div class="flex items-center justify-center min-h-[60vh] px-4">
		<div class="text-center max-w-sm">
			<div
				class="w-14 h-14 rounded-2xl bg-red-50 dark:bg-red-950/20 text-red-500 flex items-center justify-center mx-auto mb-4"
			>
				<svg class="w-7 h-7" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
					/>
				</svg>
			</div>
			<h2 class="text-lg font-bold text-slate-900 dark:text-white mb-1.5">Recipe not found</h2>
			<p class="text-sm text-slate-500 dark:text-slate-400 mb-5">
				{error || 'The requested recipe could not be loaded.'}
			</p>
			<a
				href="/"
				class="inline-flex items-center gap-1.5 py-2 px-5 bg-[#147A73] hover:bg-[#0f5c57] text-white font-semibold rounded-xl text-sm transition cursor-pointer"
			>
				<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"
					><path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M10 19l-7-7m0 0l7-7m-7 7h18"
					/></svg
				>
				Back to recipes
			</a>
		</div>
	</div>
{:else}
	<!-- Hero image — pulled up behind the navbar via negative margin -->
	<div class="recipe-hero">
		{#if recipe.image_url}
			<RecipeImage recipeId={recipe.id} imageUrl={recipe.image_url} alt={recipe.title} class="recipe-hero-img" loading="eager" />
			<div class="recipe-hero-overlay"></div>
		{:else}
			<div class="recipe-hero-placeholder">
				<svg
					class="w-12 h-12 text-[#147A73]/30 dark:text-teal-500/20"
					fill="none"
					stroke="currentColor"
					viewBox="0 0 24 24"
				>
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="1.25"
						d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253"
					/>
				</svg>
			</div>
		{/if}
	</div>

	<!-- Recipe content -->
	<div class="recipe-content">
		<!-- Top toolbar: back + actions -->
		<div class="recipe-toolbar">
			<a href="/" class="toolbar-btn" aria-label="Back to recipes">
				<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2.5"
						d="M10 19l-7-7m0 0l7-7m-7 7h18"
					/>
				</svg>
				<span>Back</span>
			</a>

			<div class="toolbar-actions">
				{#if !isOnline}
					<div class="offline-badge">
						<span class="offline-dot"></span>
						Offline
					</div>
				{/if}

				<!-- Public Share Link Button -->
				<button
					type="button"
					class="toolbar-btn"
					onclick={handleShare}
					title="Copy shareable link"
				>
					<svg class="w-3.5 h-3.5 text-teal-600 dark:text-teal-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8.684 13.342C8.886 12.938 9 12.482 9 12c0-.482-.114-.938-.316-1.342m0 2.684a3 3 0 110-2.684m0 2.684l6.632 3.316m-6.632-6l6.632-3.316m0 0a3 3 0 105.367-2.684 3 3 0 00-5.367 2.684zm0 9.316a3 3 0 105.368 2.684 3 3 0 00-5.368-2.684z" />
					</svg>
					<span>Share</span>
				</button>

				<!-- Toggle Public/Private visibility button -->
				<button
					type="button"
					class="toolbar-btn"
					onclick={togglePublicStatus}
					disabled={isTogglingPublic}
					title="Toggle public visibility"
				>
					{#if recipe.is_public}
						<svg class="w-3.5 h-3.5 text-teal-600 dark:text-teal-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3.6 9h16.8M3.6 15h16.8" />
						</svg>
						<span class="text-teal-700 dark:text-teal-300 font-bold">Public</span>
					{:else}
						<svg class="w-3.5 h-3.5 text-slate-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
						</svg>
						<span>Private</span>
					{/if}
				</button>

				<a href="/recipe/{id}/edit" class="toolbar-btn">
					<svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"
						><path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"
						/></svg
					>
					<span>Edit</span>
				</a>
				<button
					type="button"
					class="toolbar-btn danger"
					onclick={handleDelete}
					disabled={isDeleting}
				>
					<svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"
						><path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
						/></svg
					>
					<span>{isDeleting ? 'Deleting…' : 'Delete'}</span>
				</button>
			</div>
		</div>

		<!-- Title block -->
		<header class="recipe-header flex flex-col sm:flex-row sm:items-start justify-between gap-4">
			<div>
				<div class="flex items-center gap-2 mb-1 flex-wrap">
					<h1 class="recipe-title">{recipe.title}</h1>
					{#if recipe.is_public}
						<span class="px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider bg-teal-100 dark:bg-teal-950/60 text-[#147A73] dark:text-teal-400 rounded-full shrink-0">
							Public Recipe
						</span>
					{/if}
				</div>
				{#if recipe.description}
					<p class="recipe-description">{recipe.description}</p>
				{/if}
			</div>

			<button
				type="button"
				class="inline-flex items-center gap-1.5 py-2 px-3.5 bg-teal-50 dark:bg-teal-950/40 hover:bg-teal-100 dark:hover:bg-teal-900/50 text-[#147A73] dark:text-teal-300 font-semibold rounded-xl text-xs border border-teal-200 dark:border-teal-800/60 transition shrink-0 cursor-pointer disabled:opacity-50"
				onclick={handleImportRecipe}
				disabled={isImporting || isImported}
			>
				<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4" />
				</svg>
				<span>{isImported ? 'Saved to My Recipes' : isImporting ? 'Saving…' : 'Save to My Recipes'}</span>
			</button>
		</header>

		<!-- Two-column layout: sidebar + instructions -->
		<div class="recipe-body">
			<!-- Left sidebar: times → servings → ingredients -->
			<aside class="sidebar-panel">
				<!-- Cooking times / Calories -->
				{#if (recipe.prep_time_minutes || 0) + (recipe.cook_time_minutes || 0) > 0 || recipe.calories_per_serving}
					<div class="times-block">
						{#if recipe.prep_time_minutes}
							<div class="time-row">
								<svg
									class="w-3.5 h-3.5 time-icon"
									fill="none"
									stroke="currentColor"
									viewBox="0 0 24 24"
									><path
										stroke-linecap="round"
										stroke-linejoin="round"
										stroke-width="2"
										d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"
									/></svg
								>
								<span class="time-label">Prep</span>
								<span class="time-value">{recipe.prep_time_minutes} min</span>
							</div>
						{/if}
						{#if recipe.cook_time_minutes}
							<div class="time-row">
								<svg
									class="w-3.5 h-3.5 time-icon"
									fill="none"
									stroke="currentColor"
									viewBox="0 0 24 24"
									><path
										stroke-linecap="round"
										stroke-linejoin="round"
										stroke-width="2"
										d="M17.657 18.657A8 8 0 016.343 7.343S7 9 9 10c0-2 .5-5 2.986-7C14 5 16.09 5.777 17.656 7.343A7.975 7.975 0 0120 13a7.975 7.975 0 01-2.343 5.657z"
									/></svg
								>
								<span class="time-label">Cook</span>
								<span class="time-value">{recipe.cook_time_minutes} min</span>
							</div>
						{/if}
						{#if recipe.prep_time_minutes && recipe.cook_time_minutes}
							<div class="time-row total">
								<svg
									class="w-3.5 h-3.5 time-icon"
									fill="none"
									stroke="currentColor"
									viewBox="0 0 24 24"
									><path
										stroke-linecap="round"
										stroke-linejoin="round"
										stroke-width="2"
										d="M13 10V3L4 14h7v7l9-11h-7z"
									/></svg
								>
								<span class="time-label">Total</span>
								<span class="time-value"
									>{(recipe.prep_time_minutes || 0) + (recipe.cook_time_minutes || 0)} min</span
								>
							</div>
						{/if}
						{#if recipe.calories_per_serving}
							<div
								class="time-row calories border-t border-slate-100 dark:border-zinc-700/40 pt-2 mt-2"
							>
								<svg
									class="w-3.5 h-3.5 time-icon text-orange-500 dark:text-orange-400"
									fill="none"
									stroke="currentColor"
									viewBox="0 0 24 24"
								>
									<path
										stroke-linecap="round"
										stroke-linejoin="round"
										stroke-width="2"
										d="M17.657 18.657A8 8 0 016.343 7.343S7 9 9 10c0-2 .5-5 2.986-7C14 5 16.09 5.777 17.656 7.343A7.975 7.975 0 0120 13a7.975 7.975 0 01-2.343 5.657z"
									/>
								</svg>
								<span class="time-label">Calories</span>
								<span class="time-value font-bold text-orange-600 dark:text-orange-400"
									>{recipe.calories_per_serving} kcal</span
								>
							</div>
						{/if}
					</div>
				{/if}

				<!-- Ingredients -->
				<div class="ingredients-section">
					<div class="ingredients-header">
						<h2 class="section-title">Ingredients</h2>
						<ServingsScaler bind:targetServings />
					</div>

					{#if recipe.ingredients.length === 0}
						<p class="empty-state">No ingredients listed.</p>
					{:else}
						<ul class="ingredient-list">
							{#each recipe.ingredients as ingredient, index (index)}
								<li>
									<button
										type="button"
										class="ingredient-item"
										class:checked={checkedIngredients.has(index)}
										onclick={() => toggleIngredient(index)}
									>
										<span class="ingredient-check">
											{#if checkedIngredients.has(index)}
												<svg class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24"
													><path
														stroke-linecap="round"
														stroke-linejoin="round"
														stroke-width="3"
														d="M5 13l4 4L19 7"
													/></svg
												>
											{/if}
										</span>
										<span class="ingredient-text"
											>{formatIngredientDisplay(ingredient, scaleFactor)}</span
										>
									</button>
								</li>
							{/each}
						</ul>
					{/if}
				</div>
			</aside>

			<!-- Instructions -->
			<section class="instructions-panel">
				<h2 class="section-title">Method</h2>
				{#if recipe.instructions.length === 0}
					<p class="empty-state">No steps listed.</p>
				{:else}
					<ol class="instruction-list">
						{#each recipe.instructions as step, index (index)}
							<li class="instruction-step">
								<span class="step-number">{index + 1}</span>
								<p class="step-text">{step}</p>
							</li>
						{/each}
					</ol>
				{/if}
			</section>
		</div>
	</div>
{/if}

{#if showShareToast}
	<div
		class="fixed bottom-6 right-6 z-50 bg-slate-900 dark:bg-zinc-800 text-white text-xs font-semibold px-4 py-3 rounded-xl shadow-2xl border border-slate-700 dark:border-zinc-700 flex items-center gap-2 animate-bounce"
	>
		<svg class="w-4 h-4 text-teal-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
			<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M5 13l4 4L19 7" />
		</svg>
		<span>Public recipe link copied to clipboard!</span>
	</div>
{/if}

<style>
	/* ─── Hero ─── */
	.recipe-hero {
		position: relative;
		width: 100%;
		height: 180px;
		overflow: hidden;
		background: linear-gradient(135deg, #e8f5f3 0%, #f0faf8 50%, #fdf8f0 100%);
		margin-top: -64px; /* pull up behind the 4rem/64px navbar */
		z-index: 0; /* sit beneath the z-40 navbar */
		border-radius: 0 0 20px 20px;
	}

	@media (prefers-color-scheme: dark) {
		.recipe-hero {
			background: linear-gradient(135deg, #1a1a1a 0%, #141414 50%, #111111 100%);
		}
	}

	@media (min-width: 768px) {
		.recipe-hero {
			height: 240px;
			border-radius: 0 0 28px 28px;
		}
	}

	:global(.recipe-hero-img) {
		width: 100%;
		height: 100%;
		object-fit: cover;
	}

	.recipe-hero-overlay {
		position: absolute;
		inset: 0;
		background: linear-gradient(to top, rgba(0, 0, 0, 0.35) 0%, transparent 50%);
		pointer-events: none;
	}

	.recipe-hero-placeholder {
		width: 100%;
		height: 100%;
		display: flex;
		align-items: center;
		justify-content: center;
		padding-top: 48px;
	}

	/* ─── Content wrapper ─── */
	.recipe-content {
		max-width: 960px;
		margin: 0 auto;
		padding: 0 16px 60px;
	}

	@media (min-width: 768px) {
		.recipe-content {
			padding: 0 24px 60px;
		}
	}

	/* ─── Top toolbar ─── */
	.recipe-toolbar {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 12px 0;
	}

	.toolbar-actions {
		display: flex;
		align-items: center;
		gap: 6px;
	}

	.toolbar-btn {
		display: inline-flex;
		align-items: center;
		gap: 5px;
		padding: 5px 12px;
		border-radius: 8px;
		background: transparent;
		border: 1px solid #e2e8f0;
		color: #475569;
		font-size: 0.75rem;
		font-weight: 600;
		cursor: pointer;
		transition: all 0.12s;
		text-decoration: none;
		white-space: nowrap;
	}

	@media (prefers-color-scheme: dark) {
		.toolbar-btn {
			border-color: #52525b;
			color: #a1a1aa;
		}
		.toolbar-btn:hover {
			background: #3f3f46;
			border-color: #71717a;
			color: #2dd4bf;
		}
		.toolbar-btn.danger {
			color: #f87171;
			border-color: rgba(248, 113, 113, 0.2);
		}
		.toolbar-btn.danger:hover {
			background: rgba(127, 29, 29, 0.25);
			border-color: rgba(248, 113, 113, 0.3);
			color: #fca5a5;
		}
	}

	.toolbar-btn:hover {
		background: #f1f5f9;
		border-color: #cbd5e1;
		color: #147a73;
	}

	.toolbar-btn:active {
		transform: scale(0.96);
	}

	.toolbar-btn.danger {
		color: #dc2626;
		border-color: rgba(220, 38, 38, 0.2);
	}

	.toolbar-btn.danger:hover {
		background: #fef2f2;
		border-color: rgba(220, 38, 38, 0.3);
		color: #b91c1c;
	}

	.toolbar-btn.danger:disabled {
		opacity: 0.5;
		cursor: not-allowed;
	}

	/* ─── Offline badge ─── */
	.offline-badge {
		display: inline-flex;
		align-items: center;
		gap: 5px;
		padding: 4px 10px;
		border-radius: 999px;
		background: rgba(245, 158, 11, 0.08);
		border: 1px solid rgba(245, 158, 11, 0.2);
		color: #b45309;
		font-size: 0.6875rem;
		font-weight: 600;
	}

	@media (prefers-color-scheme: dark) {
		.offline-badge {
			background: rgba(245, 158, 11, 0.06);
			border-color: rgba(245, 158, 11, 0.15);
			color: #fbbf24;
		}
	}

	.offline-dot {
		width: 5px;
		height: 5px;
		border-radius: 50%;
		background: #f59e0b;
		animation: pulse 2s infinite;
	}

	@keyframes pulse {
		0%,
		100% {
			opacity: 1;
		}
		50% {
			opacity: 0.4;
		}
	}

	/* ─── Header ─── */
	.recipe-header {
		padding: 4px 0 14px;
		border-bottom: 1px solid rgba(226, 232, 240, 0.5);
	}

	@media (prefers-color-scheme: dark) {
		.recipe-header {
			border-color: rgba(82, 82, 91, 0.35);
		}
	}

	.recipe-title {
		font-family: 'Playfair Display', Georgia, serif;
		font-weight: 800;
		font-size: 1.75rem;
		line-height: 1.15;
		color: #0f172a;
		letter-spacing: -0.01em;
		margin: 0 0 4px;
	}

	@media (prefers-color-scheme: dark) {
		.recipe-title {
			color: #f8fafc;
		}
	}

	@media (min-width: 768px) {
		.recipe-title {
			font-size: 2.25rem;
		}
	}

	.recipe-description {
		font-size: 0.875rem;
		line-height: 1.6;
		color: #64748b;
		max-width: 640px;
		margin: 0;
	}

	@media (prefers-color-scheme: dark) {
		.recipe-description {
			color: #a1a1aa;
		}
	}

	/* ─── Body layout ─── */
	.recipe-body {
		display: grid;
		grid-template-columns: 1fr;
		gap: 0;
		padding-top: 16px;
	}

	@media (min-width: 768px) {
		.recipe-body {
			grid-template-columns: 260px 1fr;
			gap: 32px;
		}
	}

	@media (min-width: 1024px) {
		.recipe-body {
			grid-template-columns: 280px 1fr;
			gap: 40px;
		}
	}

	/* ─── Section titles ─── */
	.section-title {
		font-family: 'Playfair Display', Georgia, serif;
		font-weight: 700;
		font-size: 1rem;
		color: #0f172a;
		margin: 0;
		letter-spacing: -0.005em;
	}

	@media (prefers-color-scheme: dark) {
		.section-title {
			color: #f1f5f9;
		}
	}

	.empty-state {
		font-size: 0.8125rem;
		color: #94a3b8;
		font-style: italic;
		padding: 8px 0;
		margin: 0;
	}

	/* ─── Sidebar panel ─── */
	.sidebar-panel {
		padding-bottom: 20px;
		border-bottom: 1px solid rgba(226, 232, 240, 0.4);
	}

	@media (min-width: 768px) {
		.sidebar-panel {
			position: sticky;
			top: 80px;
			align-self: start;
			border-bottom: none;
			border-right: 1px solid rgba(226, 232, 240, 0.3);
			padding-right: 24px;
			padding-bottom: 0;
			max-height: calc(100vh - 100px);
			overflow-y: auto;
		}

		@media (prefers-color-scheme: dark) {
			.sidebar-panel {
				border-right-color: rgba(82, 82, 91, 0.3);
			}
		}
	}

	/* ─── Times block ─── */
	.times-block {
		display: flex;
		flex-direction: column;
		gap: 6px;
		padding-bottom: 14px;
		margin-bottom: 14px;
		border-bottom: 1px solid rgba(226, 232, 240, 0.4);
	}

	@media (prefers-color-scheme: dark) {
		.times-block {
			border-color: rgba(82, 82, 91, 0.3);
		}
	}

	.time-row {
		display: flex;
		align-items: center;
		gap: 8px;
	}

	.time-icon {
		color: #147a73;
		flex-shrink: 0;
	}

	@media (prefers-color-scheme: dark) {
		.time-icon {
			color: #2dd4bf;
		}
	}

	.time-label {
		font-size: 0.75rem;
		font-weight: 500;
		color: #64748b;
		min-width: 36px;
	}

	@media (prefers-color-scheme: dark) {
		.time-label {
			color: #a1a1aa;
		}
	}

	.time-value {
		font-size: 0.8125rem;
		font-weight: 700;
		color: #0f172a;
		margin-left: auto;
	}

	@media (prefers-color-scheme: dark) {
		.time-value {
			color: #f1f5f9;
		}
	}

	.time-row.total {
		padding-top: 4px;
		border-top: 1px dashed rgba(226, 232, 240, 0.5);
	}

	@media (prefers-color-scheme: dark) {
		.time-row.total {
			border-color: rgba(82, 82, 91, 0.3);
		}
	}

	/* ─── Ingredients section ─── */
	.ingredients-header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		margin-bottom: 10px;
	}

	/* ─── Ingredient list ─── */
	.ingredient-list {
		list-style: none;
		margin: 0;
		padding: 0;
		display: flex;
		flex-direction: column;
		gap: 1px;
	}

	.ingredient-item {
		display: flex;
		align-items: flex-start;
		gap: 8px;
		width: 100%;
		text-align: left;
		padding: 7px 8px;
		border-radius: 8px;
		background: transparent;
		border: none;
		cursor: pointer;
		font-size: 0.8125rem;
		font-weight: 500;
		color: #334155;
		line-height: 1.45;
		transition: all 0.12s;
	}

	@media (prefers-color-scheme: dark) {
		.ingredient-item {
			color: #d4d4d8;
		}
		.ingredient-item:hover {
			background: rgba(63, 63, 70, 0.4);
		}
		.ingredient-item.checked .ingredient-text {
			color: #71717a;
		}
		.ingredient-check {
			border-color: #71717a;
		}
		.ingredient-item.checked .ingredient-check {
			background: #0d9488;
			border-color: #0d9488;
		}
	}

	.ingredient-item:hover {
		background: #f8fafc;
	}

	.ingredient-item.checked .ingredient-text {
		text-decoration: line-through;
		color: #94a3b8;
	}

	.ingredient-check {
		width: 18px;
		height: 18px;
		flex-shrink: 0;
		border-radius: 5px;
		border: 1.5px solid #cbd5e1;
		display: flex;
		align-items: center;
		justify-content: center;
		margin-top: 1px;
		transition: all 0.12s;
		color: white;
		background: transparent;
	}

	.ingredient-item.checked .ingredient-check {
		background: #147a73;
		border-color: #147a73;
	}

	.ingredient-text {
		transition: all 0.15s;
	}

	/* ─── Instructions panel ─── */
	.instructions-panel {
		padding-top: 0;
	}

	@media (max-width: 767px) {
		.instructions-panel {
			padding-top: 20px;
		}
	}

	.instructions-panel .section-title {
		margin-bottom: 16px;
	}

	.instruction-list {
		list-style: none;
		margin: 0;
		padding: 0;
		display: flex;
		flex-direction: column;
		gap: 0;
	}

	.instruction-step {
		display: flex;
		align-items: flex-start;
		gap: 12px;
		padding: 14px 0;
		border-bottom: 1px solid rgba(226, 232, 240, 0.35);
	}

	@media (prefers-color-scheme: dark) {
		.instruction-step {
			border-color: rgba(82, 82, 91, 0.25);
		}
	}

	.instruction-step:last-child {
		border-bottom: none;
	}

	.step-number {
		width: 26px;
		height: 26px;
		flex-shrink: 0;
		border-radius: 50%;
		background: linear-gradient(135deg, #147a73, #0d9488);
		color: white;
		font-weight: 700;
		font-size: 0.6875rem;
		display: flex;
		align-items: center;
		justify-content: center;
		margin-top: 2px;
		box-shadow: 0 1px 3px rgba(20, 122, 115, 0.2);
	}

	.step-text {
		font-size: 0.9375rem;
		line-height: 1.65;
		color: #334155;
		margin: 0;
	}

	@media (prefers-color-scheme: dark) {
		.step-text {
			color: #e4e4e7;
		}
	}
</style>
