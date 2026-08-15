import { getAccessToken, getApiUrl } from './auth';

// Ingredient interface
export interface Ingredient {
	quantity: number | null;
	unit: string;
	name: string;
}

// Recipe interface
export interface Recipe {
	id: string;
	title: string;
	description: string | null;
	prep_time_minutes: number | null;
	cook_time_minutes: number | null;
	servings: number | null;
	image_url: string | null;
	thumbnail_url?: string | null;
	image_thumbnail?: string | null; // Micro-LQIP base64 string for zero-delay frame-0 rendering
	calories_per_serving?: number | null;
	ingredients: (string | Ingredient)[];
	instructions: string[];
	author_id: string;
	is_public?: boolean;
	created_at: string;
	updated_at: string;
}

// Database configuration
const DB_VERSION = 2;
const STORE_NAME = 'recipes';
const STORE_IMAGES = 'images';
const STORAGE_CACHE_KEY = 'pasto_recipes_cache';

function getDBName(): string {
	if (typeof window !== 'undefined' && localStorage.getItem('pasto_guest_mode') === 'true') {
		return 'pasto-demo-db';
	}
	return 'pasto-db';
}

// Open / initialize IndexedDB
function getDB(): Promise<IDBDatabase> {
	return new Promise((resolve, reject) => {
		const request = indexedDB.open(getDBName(), DB_VERSION);
		request.onupgradeneeded = () => {
			const db = request.result;
			if (!db.objectStoreNames.contains(STORE_NAME)) {
				db.createObjectStore(STORE_NAME, { keyPath: 'id' });
			}
			if (!db.objectStoreNames.contains(STORE_IMAGES)) {
				db.createObjectStore(STORE_IMAGES);
			}
		};
		request.onsuccess = () => resolve(request.result);
		request.onerror = () => reject(request.error);
	});
}

/**
 * Returns synchronously cached recipes from localStorage for 0ms frame-0 initial paint.
 * Also seeds in-memory LQIP cache immediately.
 */
export function getSynchronousCachedRecipes(): Recipe[] {
	if (typeof window === 'undefined') return [];
	try {
		const raw = localStorage.getItem(STORAGE_CACHE_KEY);
		if (!raw) return [];
		const parsed: Recipe[] = JSON.parse(raw);
		if (Array.isArray(parsed)) {
			for (const r of parsed) {
				if (r.image_thumbnail) {
					setCachedBlobUrl(r.id, r.image_thumbnail);
					if (r.image_url) setCachedBlobUrl(r.image_url, r.image_thumbnail);
					if (r.thumbnail_url) setCachedBlobUrl(r.thumbnail_url, r.image_thumbnail);
				}
			}
			return parsed;
		}
	} catch (e) {
		console.debug('Failed to read synchronous recipes cache:', e);
	}
	return [];
}

/**
 * Updates the synchronous localStorage snapshot of recipes.
 */
function updateSynchronousCache(recipes: Recipe[]): void {
	if (typeof window === 'undefined') return;
	try {
		localStorage.setItem(STORAGE_CACHE_KEY, JSON.stringify(recipes));
	} catch (e) {
		console.debug('Failed to update synchronous recipes cache:', e);
	}
}

// Save a recipe to IndexedDB
export async function saveLocalRecipe(recipe: Recipe): Promise<void> {
	// If the recipe has an image_thumbnail (micro-LQIP), seed the in-memory cache immediately
	if (recipe.image_thumbnail) {
		setCachedBlobUrl(recipe.id, recipe.image_thumbnail);
		if (recipe.image_url) setCachedBlobUrl(recipe.image_url, recipe.image_thumbnail);
		if (recipe.thumbnail_url) setCachedBlobUrl(recipe.thumbnail_url, recipe.image_thumbnail);
	}
	const db = await getDB();
	await new Promise<void>((resolve, reject) => {
		const transaction = db.transaction(STORE_NAME, 'readwrite');
		const store = transaction.objectStore(STORE_NAME);
		const request = store.put(recipe);
		request.onsuccess = () => resolve();
		request.onerror = () => reject(request.error);
	});

	// Sync updated list to synchronous cache
	const all = await getLocalRecipes();
	updateSynchronousCache(all);
}

// Retrieve all recipes from IndexedDB
export async function getLocalRecipes(): Promise<Recipe[]> {
	const db = await getDB();
	const recipes: Recipe[] = await new Promise((resolve, reject) => {
		const transaction = db.transaction(STORE_NAME, 'readonly');
		const store = transaction.objectStore(STORE_NAME);
		const request = store.getAll();
		request.onsuccess = () => resolve(request.result || []);
		request.onerror = () => reject(request.error);
	});

	// Seed in-memory cache synchronously with embedded LQIPs from each recipe
	for (const recipe of recipes) {
		if (recipe.image_thumbnail) {
			setCachedBlobUrl(recipe.id, recipe.image_thumbnail);
			if (recipe.image_url) setCachedBlobUrl(recipe.image_url, recipe.image_thumbnail);
			if (recipe.thumbnail_url) setCachedBlobUrl(recipe.thumbnail_url, recipe.image_thumbnail);
		}
	}

	updateSynchronousCache(recipes);
	return recipes;
}

// Retrieve a single recipe from IndexedDB
export async function getLocalRecipe(id: string): Promise<Recipe | null> {
	const db = await getDB();
	const recipe: Recipe | null = await new Promise((resolve, reject) => {
		const transaction = db.transaction(STORE_NAME, 'readonly');
		const store = transaction.objectStore(STORE_NAME);
		const request = store.get(id);
		request.onsuccess = () => resolve(request.result || null);
		request.onerror = () => reject(request.error);
	});

	if (recipe?.image_thumbnail) {
		setCachedBlobUrl(recipe.id, recipe.image_thumbnail);
		if (recipe.image_url) setCachedBlobUrl(recipe.image_url, recipe.image_thumbnail);
		if (recipe.thumbnail_url) setCachedBlobUrl(recipe.thumbnail_url, recipe.image_thumbnail);
	}

	return recipe;
}

// Delete a single recipe from IndexedDB
export async function deleteLocalRecipe(id: string): Promise<void> {
	const db = await getDB();
	await new Promise<void>((resolve, reject) => {
		const transaction = db.transaction(STORE_NAME, 'readwrite');
		const store = transaction.objectStore(STORE_NAME);
		const request = store.delete(id);
		request.onsuccess = () => resolve();
		request.onerror = () => reject(request.error);
	});

	const all = await getLocalRecipes();
	updateSynchronousCache(all);
}

// Clear all local recipe records
export async function clearLocalRecipes(): Promise<void> {
	const db = await getDB();
	await new Promise<void>((resolve, reject) => {
		const transaction = db.transaction(STORE_NAME, 'readwrite');
		const store = transaction.objectStore(STORE_NAME);
		const request = store.clear();
		request.onsuccess = () => resolve();
		request.onerror = () => reject(request.error);
	});
	updateSynchronousCache([]);
}

// Synchronize local IndexedDB cache with the remote FastAPI server
export async function syncRecipes(): Promise<{ success: boolean; offline: boolean }> {
	// 1. If navigator offline, skip remote sync and report offline status
	if (!navigator.onLine) {
		return { success: true, offline: true };
	}

	const token = await getAccessToken();
	if (!token) return { success: false, offline: false };

	try {
		const controller = new AbortController();
		const timeoutId = setTimeout(() => controller.abort(), 5000);

		// 2. Query the API with a 5-second timeout
		const response = await fetch(`${getApiUrl()}/v1/recipes/`, {
			headers: {
				Authorization: `Bearer ${token}`
			},
			signal: controller.signal
		});
		clearTimeout(timeoutId);

		if (!response.ok) {
			throw new Error(`Server returned HTTP ${response.status}`);
		}

		const serverRecipes: Recipe[] = await response.json();

		// 3. Refresh IndexedDB contents
		await clearLocalRecipes();
		const db = await getDB();
		await new Promise<void>((resolve, reject) => {
			const transaction = db.transaction(STORE_NAME, 'readwrite');
			const store = transaction.objectStore(STORE_NAME);
			for (const recipe of serverRecipes) {
				store.put(recipe);
				if (recipe.image_thumbnail) {
					setCachedBlobUrl(recipe.id, recipe.image_thumbnail);
					if (recipe.image_url) setCachedBlobUrl(recipe.image_url, recipe.image_thumbnail);
					if (recipe.thumbnail_url) setCachedBlobUrl(recipe.thumbnail_url, recipe.image_thumbnail);
				}
			}
			transaction.oncomplete = () => resolve();
			transaction.onerror = () => reject(transaction.error);
		});

		updateSynchronousCache(serverRecipes);

		// Background caching of lightweight thumbnail images for offline database support
		cacheRecipeImages(serverRecipes).catch((err) =>
			console.warn('Failed to pre-cache recipe images:', err)
		);

		// Notify components to update UI grid with synced data
		if (typeof window !== 'undefined') {
			window.dispatchEvent(new CustomEvent('pasto:recipes-updated'));
		}

		return { success: true, offline: false };
	} catch (err) {
		console.error('Failed to sync recipes with API:', err);
		return { success: false, offline: true };
	}
}

// In-memory object URL cache mapping image keys/urls to created Object URLs or base64 LQIPs
const blobUrlCache = new Map<string, string>();

/**
 * Sets a cached Object URL or base64 LQIP into the memory cache.
 */
export function setCachedBlobUrl(key: string, url: string): void {
	if (!key || !url) return;
	blobUrlCache.set(key, url);
}

/**
 * Returns a cached Object URL / data URL synchronously if already loaded in memory, or 'error' if it failed.
 */
export function getCachedBlobUrl(key: string | null | undefined): string | null {
	if (!key) return null;
	return blobUrlCache.get(key) || null;
}

/**
 * Retrieves an image Blob from IndexedDB or memory cache, creating and caching an Object URL.
 */
export async function loadAndCacheImageBlob(key: string): Promise<string | null> {
	if (!key) return null;
	const existing = blobUrlCache.get(key);
	if (existing && !existing.startsWith('data:')) {
		return existing === 'error' ? null : existing;
	}

	try {
		let blob = await getLocalImageBlob(key);

		// If not in IDB, and we're online, fetch it directly now so the preloader waits for it!
		if (!blob && typeof window !== 'undefined' && navigator.onLine) {
			const baseUrl = getApiUrl().replace(/\/api\/?$/, '');
			const fullUrl = key.startsWith('/') ? `${baseUrl}${key}` : key;
			const response = await fetch(fullUrl);
			if (response.ok) {
				blob = await response.blob();
				// Save it in the background so it's there next time
				saveLocalImageBlob(key, blob).catch((e) => console.warn('Failed background save', e));
			} else {
				// Cache the failure so we don't retry in the component and can instantly show a placeholder
				blobUrlCache.set(key, 'error');
				return null;
			}
		}

		if (blob) {
			const objectUrl = URL.createObjectURL(blob);
			blobUrlCache.set(key, objectUrl);
			return objectUrl;
		}
	} catch (e) {
		console.warn('Failed to load or fetch image blob:', e);
		if (key.startsWith('http://') || key.startsWith('https://')) {
			blobUrlCache.set(key, key);
			return key;
		}
	}
	return null;
}

/**
 * Pre-populates the in-memory object URL cache for a list of recipes.
 * Asynchronously loads local cached blobs without blocking UI render.
 */
export async function preloadRecipeImagesToMemory(recipes: Recipe[]): Promise<void> {
	if (typeof window === 'undefined') return;
	const promises = recipes.map(async (recipe) => {
		const targetUrl = recipe.thumbnail_url || recipe.image_url;
		if (targetUrl) {
			await loadAndCacheImageBlob(targetUrl);
		}
	});
	await Promise.allSettled(promises);
}

// Save an image Blob to IndexedDB for offline access
export async function saveLocalImageBlob(key: string, blob: Blob): Promise<void> {
	if (typeof window !== 'undefined') {
		const objectUrl = URL.createObjectURL(blob);
		blobUrlCache.set(key, objectUrl);
	}
	const db = await getDB();
	return new Promise((resolve, reject) => {
		const transaction = db.transaction(STORE_IMAGES, 'readwrite');
		const store = transaction.objectStore(STORE_IMAGES);
		const request = store.put(blob, key);
		request.onsuccess = () => resolve();
		request.onerror = () => reject(request.error);
	});
}

// Retrieve an image Blob from IndexedDB
export async function getLocalImageBlob(key: string): Promise<Blob | null> {
	const db = await getDB();
	return new Promise((resolve, reject) => {
		const transaction = db.transaction(STORE_IMAGES, 'readonly');
		const store = transaction.objectStore(STORE_IMAGES);
		const request = store.get(key);
		request.onsuccess = () => resolve(request.result || null);
		request.onerror = () => reject(request.error);
	});
}

// Pre-fetch and cache remote images (prioritizing lightweight ~20KB thumbnails) in IndexedDB for offline access
export async function cacheRecipeImages(recipes: Recipe[]): Promise<void> {
	if (typeof window === 'undefined' || !navigator.onLine) return;

	for (const recipe of recipes) {
		const targetUrl = recipe.thumbnail_url || recipe.image_url;
		if (!targetUrl) continue;

		try {
			const existing = await getLocalImageBlob(targetUrl);
			if (existing) {
				if (!blobUrlCache.has(targetUrl)) {
					const objectUrl = URL.createObjectURL(existing);
					blobUrlCache.set(targetUrl, objectUrl);
					blobUrlCache.set(recipe.id, objectUrl);
				}
				continue;
			}

			// Fetch remote image (thumbnail) and cache blob
			const baseUrl = getApiUrl().replace(/\/api\/?$/, '');
			const fullUrl = targetUrl.startsWith('/') ? `${baseUrl}${targetUrl}` : targetUrl;

			const response = await fetch(fullUrl);
			if (response.ok) {
				const blob = await response.blob();
				const objectUrl = URL.createObjectURL(blob);
				blobUrlCache.set(targetUrl, objectUrl);
				blobUrlCache.set(recipe.id, objectUrl);
				if (recipe.image_url) blobUrlCache.set(recipe.image_url, objectUrl);
				await saveLocalImageBlob(targetUrl, blob);
				await saveLocalImageBlob(recipe.id, blob);
			}
		} catch (err) {
			console.warn(`Failed to cache image for recipe ${recipe.id}:`, err);
		}
	}
}

// Fetch a single public or accessible recipe from the remote server by ID
export async function fetchRemotePublicRecipe(id: string): Promise<Recipe | null> {
	if (typeof window === 'undefined' || !navigator.onLine) return null;
	try {
		const token = await getAccessToken();
		const headers: Record<string, string> = {};
		if (token) {
			headers['Authorization'] = `Bearer ${token}`;
		}
		const response = await fetch(`${getApiUrl()}/v1/recipes/${id}`, { headers });
		if (response.ok) {
			const recipe: Recipe = await response.json();
			return recipe;
		}
	} catch (err) {
		console.error('Failed to fetch remote public recipe:', err);
	}
	return null;
}
