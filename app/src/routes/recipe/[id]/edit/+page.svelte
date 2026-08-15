<script lang="ts">
	import { onMount } from 'svelte';
	import { page } from '$app/stores';
	import { getLocalRecipe, type Recipe } from '$lib/db';
	import RecipeForm from '$lib/components/RecipeForm.svelte';
	import OcrUploader from '$lib/components/OcrUploader.svelte';

	let recipe: Recipe | null = $state(null);
	let loading: boolean = $state(true);
	let error: string | null = $state(null);
	let showOcrModal: boolean = $state(false);
	let ocrNotice: string | null = $state(null);

	onMount(async () => {
		const id = $page.params.id;
		if (!id) {
			error = 'No recipe ID provided.';
			loading = false;
			return;
		}

		try {
			const found = await getLocalRecipe(id);
			if (found) {
				recipe = found;
			} else {
				error = 'Recipe not found.';
			}
		} catch (e) {
			console.error('Error loading recipe:', e);
			error = 'Failed to load recipe.';
		} finally {
			loading = false;
		}
	});

	function handleOcrParsed(data: Record<string, unknown>) {
		if (!recipe) return;

		recipe = {
			...recipe,
			title: typeof data.title === 'string' ? data.title : recipe.title,
			description:
				data.description !== undefined
					? typeof data.description === 'string'
						? data.description
						: null
					: recipe.description,
			prep_time_minutes:
				data.prep_time_minutes != null ? Number(data.prep_time_minutes) : recipe.prep_time_minutes,
			cook_time_minutes:
				data.cook_time_minutes != null ? Number(data.cook_time_minutes) : recipe.cook_time_minutes,
			servings: data.servings != null ? Number(data.servings) : recipe.servings,
			calories_per_serving:
				data.calories_per_serving != null
					? Number(data.calories_per_serving)
					: recipe.calories_per_serving,
			ingredients:
				Array.isArray(data.ingredients) && data.ingredients.length > 0
					? data.ingredients.map((ing) => {
							const item = ing && typeof ing === 'object' ? (ing as Record<string, unknown>) : {};
							return {
								quantity: item.quantity != null ? Number(item.quantity) : null,
								unit: typeof item.unit === 'string' ? item.unit : '',
								name: typeof item.name === 'string' ? item.name : ''
							};
						})
					: recipe.ingredients,
			instructions:
				Array.isArray(data.instructions) && data.instructions.length > 0
					? data.instructions.map(String)
					: recipe.instructions
		};

		showOcrModal = false;
		ocrNotice = 'Recipe fields updated from photo scan! Review and save changes below.';
	}
</script>

<svelte:head>
	<title>{recipe ? `Edit ${recipe.title}` : 'Edit Recipe'}</title>
</svelte:head>

<div class="edit-recipe-root">
	<div class="page-content">
		<div class="page-toolbar">
			<a href="/recipe/{$page.params.id}" class="toolbar-btn">
				<svg
					width="14"
					height="14"
					viewBox="0 0 24 24"
					fill="none"
					stroke="currentColor"
					stroke-width="2.5"
					stroke-linecap="round"
					stroke-linejoin="round"
				>
					<line x1="19" y1="12" x2="5" y2="12"></line>
					<polyline points="12 19 5 12 12 5"></polyline>
				</svg>
				Cancel
			</a>

			{#if recipe && !loading}
				<button
					type="button"
					class="toolbar-btn ocr-btn"
					onclick={() => (showOcrModal = !showOcrModal)}
				>
					<svg
						width="14"
						height="14"
						viewBox="0 0 24 24"
						fill="none"
						stroke="currentColor"
						stroke-width="2"
						stroke-linecap="round"
						stroke-linejoin="round"
					>
						<path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z" />
						<polyline points="14 2 14 8 20 8" />
						<circle cx="12" cy="13" r="3" />
					</svg>
					<span>{showOcrModal ? 'Close Scanner' : 'Re-scan Photo'}</span>
				</button>
			{/if}
		</div>

		<div class="page-header">
			<h1 class="page-title">{recipe ? `Edit ${recipe.title}` : 'Edit Recipe'}</h1>
			<p class="page-subtitle">Make changes to your recipe below</p>
		</div>

		{#if ocrNotice}
			<div class="ocr-notice">
				<span>{ocrNotice}</span>
				<button type="button" class="ocr-notice-close" onclick={() => (ocrNotice = null)}>✕</button>
			</div>
		{/if}

		{#if showOcrModal}
			<div class="ocr-section">
				<OcrUploader onOcrParsed={handleOcrParsed} />
			</div>
		{/if}

		{#if loading}
			<div class="loading-container">
				<div class="spinner"></div>
			</div>
		{:else if error}
			<div class="error-container">
				<div class="error-card">
					<svg
						class="error-icon"
						width="32"
						height="32"
						viewBox="0 0 24 24"
						fill="none"
						stroke="currentColor"
						stroke-width="2"
						stroke-linecap="round"
						stroke-linejoin="round"
					>
						<circle cx="12" cy="12" r="10"></circle>
						<line x1="12" y1="8" x2="12" y2="12"></line>
						<line x1="12" y1="16" x2="12.01" y2="16"></line>
					</svg>
					<h2>Recipe Not Found</h2>
					<p>{error}</p>
					<a href="/" class="home-link">Return to Home</a>
				</div>
			</div>
		{:else if recipe}
			{#key recipe.updated_at}
				<RecipeForm initialRecipe={recipe} isEdit={true} />
			{/key}
		{/if}
	</div>
</div>

<style>
	.edit-recipe-root {
		display: flex;
		flex-direction: column;
		min-height: 100vh;
		position: relative;
	}

	.page-content {
		max-width: 960px;
		margin: 0 auto;
		padding: 24px 16px 60px;
		width: 100%;
		position: relative;
		z-index: 1;
		box-sizing: border-box;
	}

	@media (min-width: 768px) {
		.page-content {
			padding: 32px 24px 60px;
		}
	}

	.page-toolbar {
		display: flex;
		justify-content: space-between;
		align-items: center;
		margin: 24px 0 16px 0;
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
		text-decoration: none;
		transition: all 0.2s ease;
	}

	.toolbar-btn:hover {
		background: #f1f5f9;
		border-color: #cbd5e1;
		color: #147a73;
	}

	.toolbar-btn:active {
		transform: scale(0.96);
	}

	@media (prefers-color-scheme: dark) {
		.toolbar-btn {
			border-color: #52525b;
			color: #a1a1aa;
		}
		.toolbar-btn:hover {
			background: #3f3f46;
			color: #2dd4bf;
		}
	}

	.page-header {
		margin-bottom: 32px;
	}

	.page-title {
		font-family: 'Playfair Display', serif;
		font-weight: 800;
		font-size: 2rem;
		color: #0f172a;
		margin: 0 0 8px 0;
		line-height: 1.2;
	}

	.page-subtitle {
		color: #64748b;
		font-size: 1rem;
		margin: 0;
	}

	@media (min-width: 768px) {
		.page-title {
			font-size: 2.5rem;
		}
	}

	@media (prefers-color-scheme: dark) {
		.page-title {
			color: #f8fafc;
		}
		.page-subtitle {
			color: #94a3b8;
		}
	}

	.loading-container {
		display: flex;
		justify-content: center;
		align-items: center;
		min-height: 40vh;
	}

	.spinner {
		width: 40px;
		height: 40px;
		border: 3px solid #e2e8f0;
		border-top-color: #147a73;
		border-radius: 50%;
		animation: spin 1s linear infinite;
	}

	@keyframes spin {
		to {
			transform: rotate(360deg);
		}
	}

	@media (prefers-color-scheme: dark) {
		.spinner {
			border-color: #334155;
			border-top-color: #2dd4bf;
		}
	}

	.error-container {
		display: flex;
		justify-content: center;
		align-items: center;
		min-height: 40vh;
	}

	.error-card {
		background: white;
		border: 1px solid #fee2e2;
		border-radius: 16px;
		padding: 32px;
		text-align: center;
		max-width: 400px;
		box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.05);
	}

	.error-icon {
		color: #ef4444;
		margin-bottom: 16px;
	}

	.error-card h2 {
		margin: 0 0 12px 0;
		font-size: 1.25rem;
		color: #0f172a;
	}

	.error-card p {
		margin: 0 0 24px 0;
		color: #64748b;
	}

	.home-link {
		display: inline-block;
		background: #147a73;
		color: white;
		padding: 10px 20px;
		border-radius: 8px;
		text-decoration: none;
		font-weight: 600;
		transition: background-color 0.2s;
	}

	.home-link:hover {
		background: #0f5e58;
	}

	.ocr-btn {
		color: #147a73;
		border-color: rgba(20, 122, 115, 0.3);
		background: #f0fdfa;
	}

	.ocr-btn:hover {
		background: #ccfbf1;
		border-color: #147a73;
		color: #0f766e;
	}

	.ocr-notice {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 12px;
		background: #f0fdfa;
		border: 1px solid #147a73;
		color: #0f766e;
		font-size: 0.875rem;
		font-weight: 500;
		padding: 12px 16px;
		border-radius: 12px;
		margin-bottom: 24px;
	}

	.ocr-notice-close {
		background: transparent;
		border: none;
		color: #0f766e;
		font-weight: bold;
		cursor: pointer;
		padding: 4px;
	}

	.ocr-section {
		margin-bottom: 32px;
	}

	@media (prefers-color-scheme: dark) {
		.ocr-btn {
			color: #2dd4bf;
			border-color: rgba(45, 212, 191, 0.3);
			background: rgba(20, 122, 115, 0.2);
		}
		.ocr-btn:hover {
			background: rgba(20, 122, 115, 0.4);
			border-color: #2dd4bf;
			color: #5eead4;
		}
		.ocr-notice {
			background: rgba(20, 122, 115, 0.2);
			border-color: #2dd4bf;
			color: #5eead4;
		}
		.ocr-notice-close {
			color: #5eead4;
		}
		.error-card {
			background: #1e293b;
			border-color: #7f1d1d;
			box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.5);
		}
		.error-card h2 {
			color: #f8fafc;
		}
		.error-card p {
			color: #94a3b8;
		}
		.home-link {
			background: #2dd4bf;
			color: #0f172a;
		}
		.home-link:hover {
			background: #14b8a6;
		}
	}
</style>
