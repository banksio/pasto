<script lang="ts">
	import { onMount } from 'svelte';
	import { SvelteSet } from 'svelte/reactivity';
	import {
		getLocalRecipes,
		saveLocalRecipe,
		preloadRecipeImagesToMemory,
		getSynchronousCachedRecipes,
		type Recipe
	} from '$lib/db';
	import { MOCK_RECIPES } from '$lib/mockRecipes';
	import { searchQuery } from '$lib/searchStore';
	import HeroBanner from '$lib/components/HeroBanner.svelte';
	import FilterSidebar from '$lib/components/FilterSidebar.svelte';
	import RecipeGrid from '$lib/components/RecipeGrid.svelte';

	// Synchronous initial cache snapshot for true 0ms frame-0 first paint
	const initialCached = getSynchronousCachedRecipes();

	function pickHero(list: Recipe[]): Recipe | null {
		if (list.length === 0) return null;
		const withImages = list.filter((r) => r.image_url || r.thumbnail_url || r.image_thumbnail);
		const pool = withImages.length > 0 ? withImages : list;
		return pool[Math.floor(Math.random() * pool.length)];
	}

	// Component reactive states using Svelte 5 runes
	let recipes = $state<Recipe[]>(initialCached);
	let isLoadingRecipes = $state(initialCached.length === 0);

	// Sidebar filter states
	let selectedTime = $state<string | null>(null);

	// Selected random hero recipe
	let heroRecipe = $state<Recipe | null>(pickHero(initialCached));

	// Saved recipes tracker for UI hearts
	let savedRecipeIds = new SvelteSet<string>();

	async function loadRecipes() {
		try {
			let fetched = await getLocalRecipes();

			if (
				fetched.length === 0 &&
				typeof window !== 'undefined' &&
				localStorage.getItem('pasto_guest_mode') === 'true'
			) {
				for (const r of MOCK_RECIPES) {
					await saveLocalRecipe(r);
				}
				fetched = await getLocalRecipes();
			}

			recipes = fetched;
			isLoadingRecipes = false;

			if (recipes.length > 0 && !heroRecipe) {
				const withImages = recipes.filter(
					(r) => r.image_url || r.thumbnail_url || r.image_thumbnail
				);
				const pool = withImages.length > 0 ? withImages : recipes;
				heroRecipe = pool[Math.floor(Math.random() * pool.length)];
			}

			// Preload full / thumbnail images to memory cache in background
			preloadRecipeImagesToMemory(fetched).catch((err) =>
				console.warn('Background image preloading failed:', err)
			);
		} catch (err) {
			console.error('Failed to load local recipes:', err);
		} finally {
			isLoadingRecipes = false;
		}
	}

	onMount(() => {
		loadRecipes();

		const handleUpdate = () => {
			loadRecipes();
		};
		if (typeof window !== 'undefined') {
			window.addEventListener('pasto:recipes-updated', handleUpdate, { passive: true });
		}

		return () => {
			if (typeof window !== 'undefined') {
				window.removeEventListener('pasto:recipes-updated', handleUpdate);
			}
		};
	});

	function toggleSave(id: string, event: Event) {
		event.preventDefault();
		event.stopPropagation();
		if (savedRecipeIds.has(id)) {
			savedRecipeIds.delete(id);
		} else {
			savedRecipeIds.add(id);
		}
	}

	// Filter derived logic - calculated once for maximum efficiency
	let filteredRecipes = $derived.by(() => {
		let list = recipes;
		const query = $searchQuery.trim().toLowerCase();

		if (query) {
			list = list.filter(
				(r) =>
					r.title.toLowerCase().includes(query) ||
					(r.description && r.description.toLowerCase().includes(query))
			);
		}

		if (selectedTime) {
			list = list.filter((r) => {
				const totalTime = (r.prep_time_minutes || 0) + (r.cook_time_minutes || 0);
				if (selectedTime === 'Under 30m') return totalTime < 30;
				if (selectedTime === '30-60m') return totalTime >= 30 && totalTime <= 60;
				return true;
			});
		}

		return list;
	});

	let sidebarSalmon = $derived(recipes.find((r) => r.id === 'seared-salmon'));

	let gridRecipesDesktop = $derived(
		sidebarSalmon ? filteredRecipes.filter((r) => r.id !== sidebarSalmon?.id) : filteredRecipes
	);
	let gridRecipesMobile = $derived(filteredRecipes);
</script>

<svelte:head>
	<title>Recipes</title>
</svelte:head>

<div class="home-root">
	{#if heroRecipe}
		<HeroBanner {heroRecipe} />
	{/if}

	<div class="content-wrap">
		<!-- Desktop View (md and up) -->
		<div class="desktop-layout">
			<FilterSidebar bind:selectedTime sidebarFeature={sidebarSalmon} />
			<RecipeGrid
				recipes={gridRecipesDesktop}
				isLoading={isLoadingRecipes}
				{savedRecipeIds}
				onToggleSave={toggleSave}
			/>
		</div>

		<!-- Mobile View (under md) -->
		<div class="mobile-layout">
			<RecipeGrid
				recipes={gridRecipesMobile}
				isLoading={isLoadingRecipes}
				{savedRecipeIds}
				onToggleSave={toggleSave}
			/>
		</div>
	</div>
</div>

<style>
	.home-root {
		width: 100%;
		display: flex;
		flex-direction: column;
		flex-grow: 1;
	}

	.content-wrap {
		max-width: 1120px;
		margin: 0 auto;
		width: 100%;
		padding: 0 16px;
		flex-grow: 1;
	}

	@media (min-width: 768px) {
		.content-wrap {
			padding: 0 24px;
		}
	}

	.desktop-layout {
		display: none;
		padding-top: 20px;
		padding-bottom: 40px;
	}

	@media (min-width: 768px) {
		.desktop-layout {
			display: grid;
			grid-template-columns: 200px 1fr;
			gap: 28px;
		}
	}

	@media (min-width: 1024px) {
		.desktop-layout {
			grid-template-columns: 220px 1fr;
			gap: 36px;
		}
	}

	.mobile-layout {
		display: block;
		padding: 12px 0 24px;
	}

	@media (min-width: 768px) {
		.mobile-layout {
			display: none;
		}
	}
</style>
