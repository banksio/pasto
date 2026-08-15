---
colors:
  primary: "#14b8a633"
  primaryTextLight: "#134e4a"
  primaryTextDark: "#ccfbf1"
  background: "#f8fafc"
  backgroundDark: "#18181b"
  text: "#1e293b"
  textDark: "#f1f5f9"
typography:
  sans:
    fontFamily: 'Inter, system-ui, -apple-system, sans-serif'
  serif:
    fontFamily: '"Playfair Display", Georgia, serif'
spacing:
  sm: "0.5rem"
  md: "1rem"
  lg: "1.5rem"
rounded:
  sm: "0.25rem"
  md: "0.5rem"
  lg: "0.75rem"
animations:
  - fade-in: "0.2s cubic-bezier(0.16, 1, 0.3, 1)"
  - slide-up: "0.25s cubic-bezier(0.16, 1, 0.3, 1)"
  - scale-in: "0.2s cubic-bezier(0.34, 1.56, 0.64, 1)"
  - scan: "2s infinite ease-in-out"
  - refresh-pulse: "1.5s ease-in-out infinite"
frameworks:
  css: "Tailwind CSS v4.0"
  js: "SvelteKit"
---

# Pasto Design System

This `DESIGN.md` file acts as the source of truth for the **Pasto** UI and UX. It is designed to be read by both human developers and AI coding agents to ensure consistent design application across the codebase.

## 🎨 Core Identity
Pasto features a modern, clean, and highly readable interface. It balances the practical clarity of sans-serif typography for functional UI elements with the elegance of serif typography for emphasis and headings.

## ✍️ Typography
We rely on two main font families:
- **Sans-serif (Inter)**: Use for body text, inputs, buttons, and navigation. This is the default font.
- **Serif (Playfair Display)**: Use sparingly for large headings (e.g., Recipe titles, Hero text) or stylized accents.

## 🌈 Color Palette
We use a neutral slate/zinc palette to keep the focus on the content (recipes, images), with teal used exclusively as an interactive accent.

- **Backgrounds**: Use `#f8fafc` for light mode and `#18181b` for dark mode.
- **Text**: Use `#1e293b` for light mode and `#f1f5f9` for dark mode.
- **Accents**: Selection highlights use `#14b8a633` with `#134e4a` (light) or `#ccfbf1` (dark).

## 🚀 Motion and Animation
Animations should feel responsive and fluid without being distracting. Use our custom utility classes defined in `app/src/app.css`:
- `animate-fade-in`: For standard appearance transitions.
- `animate-slide-up`: Ideal for list items, cards, or notifications entering the screen.
- `animate-scale-in`: Best for modals, dialogs, and popovers.
- **Hardware Acceleration**: For complex or continuous animations (like `animate-scan` or `animate-refresh-pulse`), ensure you apply `.gpu-layer` or `.will-change-transform` to maintain a smooth 60fps frame rate.

## 🏗️ Architecture & Best Practices
- **Tailwind CSS v4.0**: Styling is handled by Tailwind v4.0. We use the modern `@theme` directive in `app/src/app.css` rather than a legacy `tailwind.config.js`.
- **SvelteKit Components**: Build UI using Svelte components. Keep them scoped and modular.
- **Dark Mode**: All UI components must support dark mode using the `dark:` variant in Tailwind.
