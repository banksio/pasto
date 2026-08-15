<script lang="ts">
	import { fade, fly } from 'svelte/transition';
	import OcrUploader from '$lib/components/OcrUploader.svelte';
	import RecipeForm from '$lib/components/RecipeForm.svelte';
	import type { Recipe } from '$lib/db';

	type Mode = 'choose' | 'ocr' | 'form';
	let mode = $state<Mode>('choose');
	let ocrInitialRecipe = $state<Recipe | null>(null);
	let showOcrBanner = $state(false);

	function handleOcrParsed(data: Record<string, unknown>) {
		const now = new Date().toISOString();
		ocrInitialRecipe = {
			id: crypto.randomUUID(),
			title: typeof data.title === 'string' ? data.title : '',
			description: typeof data.description === 'string' ? data.description : null,
			prep_time_minutes: data.prep_time_minutes != null ? Number(data.prep_time_minutes) : null,
			cook_time_minutes: data.cook_time_minutes != null ? Number(data.cook_time_minutes) : null,
			servings: data.servings != null ? Number(data.servings) : null,
			image_url: null,
			calories_per_serving:
				data.calories_per_serving != null ? Number(data.calories_per_serving) : null,
			ingredients: Array.isArray(data.ingredients)
				? data.ingredients.map((ing) => {
						const item = ing && typeof ing === 'object' ? (ing as Record<string, unknown>) : {};
						return {
							quantity: item.quantity != null ? Number(item.quantity) : null,
							unit: typeof item.unit === 'string' ? item.unit : '',
							name: typeof item.name === 'string' ? item.name : ''
						};
					})
				: [],
			instructions: Array.isArray(data.instructions) ? data.instructions.map(String) : [],
			author_id: '',
			is_public: false,
			created_at: now,
			updated_at: now
		} as Recipe;
		showOcrBanner = true;
		mode = 'form';
	}

	function goBack() {
		if (mode === 'choose') return;
		mode = 'choose';
		ocrInitialRecipe = null;
		showOcrBanner = false;
	}
</script>

<svelte:head>
	<title>New Recipe</title>
</svelte:head>

<div class="new-recipe-root">
	<div class="page-content">
		<div class="page-toolbar">
			{#if mode === 'choose'}
				<a href="/" class="toolbar-btn">
					<svg
						xmlns="http://www.w3.org/2000/svg"
						width="20"
						height="20"
						viewBox="0 0 24 24"
						fill="none"
						stroke="currentColor"
						stroke-width="2"
						stroke-linecap="round"
						stroke-linejoin="round"><path d="m15 18-6-6 6-6" /></svg
					>
					Back
				</a>
			{:else}
				<button type="button" class="toolbar-btn" onclick={goBack}>
					<svg
						xmlns="http://www.w3.org/2000/svg"
						width="20"
						height="20"
						viewBox="0 0 24 24"
						fill="none"
						stroke="currentColor"
						stroke-width="2"
						stroke-linecap="round"
						stroke-linejoin="round"><path d="m15 18-6-6 6-6" /></svg
					>
					Back
				</button>
			{/if}
		</div>

		<div class="page-header">
			<h1 class="page-title">
				{#if mode === 'choose'}Add New Recipe
				{:else if mode === 'ocr'}Scan a Recipe
				{:else}Create Recipe{/if}
			</h1>
			<p class="page-subtitle">
				{#if mode === 'choose'}How would you like to add your recipe?
				{:else if mode === 'ocr'}Upload a photo of a recipe card, book, or printout.
				{:else}Fill in the details of your recipe.{/if}
			</p>
		</div>

		<div class="mode-container">
			{#if mode === 'choose'}
				<div
					class="mode-view chooser-grid"
					in:fly={{ y: 8, duration: 200, delay: 60 }}
					out:fade={{ duration: 140 }}
				>
					<button type="button" class="chooser-card" onclick={() => (mode = 'ocr')}>
						<div class="chooser-icon teal-icon">
							<svg
								xmlns="http://www.w3.org/2000/svg"
								width="32"
								height="32"
								viewBox="0 0 24 24"
								fill="none"
								stroke="currentColor"
								stroke-width="2"
								stroke-linecap="round"
								stroke-linejoin="round"
								><path
									d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z"
								/><polyline points="14 2 14 8 20 8" /><circle cx="12" cy="13" r="3" /><path
									d="m16 17-2.09-2.09"
								/></svg
							>
						</div>
						<h3 class="chooser-title">Scan a Recipe</h3>
						<p class="chooser-desc">
							Upload a photo of a recipe book, handwriting, or printout. Gemma 4 will extract
							everything automatically.
						</p>
					</button>
					<button type="button" class="chooser-card" onclick={() => (mode = 'form')}>
						<div class="chooser-icon slate-icon">
							<svg
								xmlns="http://www.w3.org/2000/svg"
								width="32"
								height="32"
								viewBox="0 0 24 24"
								fill="none"
								stroke="currentColor"
								stroke-width="2"
								stroke-linecap="round"
								stroke-linejoin="round"
								><path d="M17 3a2.85 2.83 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5Z" /><path
									d="m15 5 4 4"
								/></svg
							>
						</div>
						<h3 class="chooser-title">Enter Manually</h3>
						<p class="chooser-desc">
							Type in your recipe from scratch with full control over every detail.
						</p>
					</button>
				</div>
			{:else if mode === 'ocr'}
				<div
					class="mode-view"
					in:fly={{ y: 8, duration: 200, delay: 60 }}
					out:fade={{ duration: 140 }}
				>
					<OcrUploader onOcrParsed={handleOcrParsed} />
				</div>
			{:else if mode === 'form'}
				<div
					class="mode-view"
					in:fly={{ y: 8, duration: 200, delay: 60 }}
					out:fade={{ duration: 140 }}
				>
					{#if showOcrBanner}
						<div class="ocr-banner">
							<svg
								xmlns="http://www.w3.org/2000/svg"
								width="20"
								height="20"
								viewBox="0 0 24 24"
								fill="none"
								stroke="currentColor"
								stroke-width="2"
								stroke-linecap="round"
								stroke-linejoin="round"
								><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" /><path d="m9 11 3 3L22 4" /></svg
							>
							<span
								>Recipe scanned successfully! We've pre-filled the fields below — feel free to
								review and adjust.</span
							>
							<button
								type="button"
								class="ocr-banner-close"
								aria-label="Close banner"
								onclick={() => (showOcrBanner = false)}
							>
								<svg
									xmlns="http://www.w3.org/2000/svg"
									width="16"
									height="16"
									viewBox="0 0 24 24"
									fill="none"
									stroke="currentColor"
									stroke-width="2"
									stroke-linecap="round"
									stroke-linejoin="round"><path d="M18 6 6 18" /><path d="m6 6 12 12" /></svg
								>
							</button>
						</div>
					{/if}
					<RecipeForm initialRecipe={ocrInitialRecipe} isEdit={false} />
				</div>
			{/if}
		</div>
	</div>
</div>

<style>
	.new-recipe-root {
		display: flex;
		flex-direction: column;
		width: 100%;
		min-height: 100vh;
	}

	.page-content {
		position: relative;
		z-index: 1;
		width: 100%;
		max-width: 960px;
		margin: 0 auto;
		padding: 2rem 1.5rem;
		display: flex;
		flex-direction: column;
		gap: 2rem;
	}

	.mode-container {
		display: grid;
		grid-template-areas: 'mode-stack';
		width: 100%;
	}

	.mode-view {
		grid-area: mode-stack;
		width: 100%;
		align-self: start;
		will-change: opacity, transform;
	}

	.page-toolbar {
		display: flex;
		align-items: center;
	}

	.toolbar-btn {
		display: inline-flex;
		align-items: center;
		gap: 0.5rem;
		padding: 0.5rem 1rem 0.5rem 0.5rem;
		background: rgba(255, 255, 255, 0.7);
		border: 1px solid #e2e8f0;
		border-radius: 0.5rem;
		color: #475569;
		font-size: 0.875rem;
		font-weight: 500;
		text-decoration: none;
		cursor: pointer;
		transition: all 0.2s ease;
		backdrop-filter: blur(8px);
		-webkit-backdrop-filter: blur(8px);
	}

	.toolbar-btn:hover {
		background: #ffffff;
		color: #147a73;
		border-color: #147a73;
		box-shadow: 0 2px 4px rgba(20, 122, 115, 0.1);
	}

	@media (prefers-color-scheme: dark) {
		.toolbar-btn {
			background: rgba(30, 41, 59, 0.7);
			border-color: #334155;
			color: #cbd5e1;
		}
		.toolbar-btn:hover {
			background: #1e293b;
			color: #2dd4bf;
			border-color: #2dd4bf;
			box-shadow: 0 2px 4px rgba(45, 212, 191, 0.1);
		}
	}

	.page-header {
		display: flex;
		flex-direction: column;
		gap: 0.5rem;
		margin-top: 1rem;
	}

	.page-title {
		font-family: 'Playfair Display', serif;
		font-size: 2.5rem;
		font-weight: 700;
		color: #0f172a;
		margin: 0;
		line-height: 1.2;
	}

	.page-subtitle {
		font-size: 1.125rem;
		color: #64748b;
		margin: 0;
	}

	@media (prefers-color-scheme: dark) {
		.page-title {
			color: #f8fafc;
		}
		.page-subtitle {
			color: #94a3b8;
		}
	}

	.chooser-grid {
		display: grid;
		grid-template-columns: 1fr;
		gap: 1.5rem;
		margin-top: 2rem;
	}

	@media (min-width: 768px) {
		.chooser-grid {
			grid-template-columns: 1fr 1fr;
			gap: 2rem;
		}
	}

	.chooser-card {
		display: flex;
		flex-direction: column;
		align-items: flex-start;
		text-align: left;
		background: #ffffff;
		border: 1px solid #e2e8f0;
		border-radius: 1.5rem;
		padding: 2.5rem 2rem;
		cursor: pointer;
		transition:
			transform 0.2s cubic-bezier(0.16, 1, 0.3, 1),
			border-color 0.2s ease,
			box-shadow 0.2s ease;
		box-shadow:
			0 4px 6px -1px rgba(0, 0, 0, 0.05),
			0 2px 4px -2px rgba(0, 0, 0, 0.025);
		will-change: transform;
	}

	.chooser-card:hover {
		transform: translateY(-4px) scale(1.01);
		border-color: #147a73;
		box-shadow:
			0 20px 25px -5px rgba(20, 122, 115, 0.1),
			0 8px 10px -6px rgba(20, 122, 115, 0.05);
	}

	.chooser-card:active {
		transform: translateY(0) scale(0.98);
		transition-duration: 0.08s;
	}

	@media (prefers-color-scheme: dark) {
		.chooser-card {
			background: #1e293b;
			border-color: #334155;
			box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.2);
		}
		.chooser-card:hover {
			border-color: #2dd4bf;
			box-shadow:
				0 20px 25px -5px rgba(45, 212, 191, 0.15),
				0 8px 10px -6px rgba(45, 212, 191, 0.1);
		}
	}

	.chooser-icon {
		display: flex;
		align-items: center;
		justify-content: center;
		width: 64px;
		height: 64px;
		border-radius: 50%;
		margin-bottom: 1.5rem;
	}

	.chooser-icon.teal-icon {
		background: #f0fdfa;
		color: #147a73;
	}

	.chooser-icon.slate-icon {
		background: #f8fafc;
		color: #475569;
	}

	@media (prefers-color-scheme: dark) {
		.chooser-icon.teal-icon {
			background: rgba(20, 122, 115, 0.2);
			color: #2dd4bf;
		}
		.chooser-icon.slate-icon {
			background: #334155;
			color: #cbd5e1;
		}
	}

	.chooser-title {
		font-family: 'Playfair Display', serif;
		font-size: 1.5rem;
		font-weight: 600;
		color: #0f172a;
		margin: 0 0 0.75rem 0;
	}

	.chooser-desc {
		font-size: 1rem;
		color: #64748b;
		line-height: 1.6;
		margin: 0;
	}

	@media (prefers-color-scheme: dark) {
		.chooser-title {
			color: #f8fafc;
		}
		.chooser-desc {
			color: #94a3b8;
		}
	}

	.ocr-banner {
		display: flex;
		align-items: flex-start;
		gap: 0.75rem;
		background: #f0fdfa;
		border: 1px solid #147a73;
		border-radius: 0.75rem;
		padding: 1rem;
		margin-bottom: 2rem;
		color: #134e4a;
		box-shadow: 0 2px 4px rgba(20, 122, 115, 0.05);
	}

	.ocr-banner span {
		flex: 1;
		font-size: 0.95rem;
		line-height: 1.5;
	}

	.ocr-banner svg:first-child {
		flex-shrink: 0;
		color: #147a73;
		margin-top: 0.125rem;
	}

	.ocr-banner-close {
		flex-shrink: 0;
		background: transparent;
		border: none;
		color: #0f766e;
		padding: 0.25rem;
		cursor: pointer;
		border-radius: 0.25rem;
		display: flex;
		align-items: center;
		justify-content: center;
		transition: background 0.2s;
	}

	.ocr-banner-close:hover {
		background: rgba(20, 122, 115, 0.1);
	}

	@media (prefers-color-scheme: dark) {
		.ocr-banner {
			background: rgba(20, 122, 115, 0.15);
			border-color: #0d9488;
			color: #ccfbf1;
		}
		.ocr-banner svg:first-child {
			color: #2dd4bf;
		}
		.ocr-banner-close {
			color: #99f6e4;
		}
		.ocr-banner-close:hover {
			background: rgba(45, 212, 191, 0.2);
		}
	}
</style>
