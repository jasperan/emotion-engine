/** @type {import('tailwindcss').Config} */
export default {
	content: ['./src/**/*.{html,js,svelte,ts}'],
	theme: {
		extend: {
			fontFamily: {
				sans: ['DM Sans', 'system-ui', 'sans-serif'],
				display: ['Fraunces', 'Georgia', 'serif'],
				mono: ['JetBrains Mono', 'monospace']
			},
			colors: {
				background: '#0e0f14',
				surface: '#181a22',
				'surface-alt': '#22252e',
				outline: '#3a3d48',
				// Text, strongest to weakest. `muted` still clears 4.5:1 on every surface.
				'on-background': '#e2e2e6',
				'on-surface': '#a8aab8',
				muted: '#9194a4',
				// Interaction: the main action, the selection, and who just moved.
				primary: '#8fb4e0',
				'on-primary': '#0a2a4a',
				// Each measure keeps its colour everywhere it appears.
				hazard: '#e0b06a',
				stress: '#b8a6d9',
				health: '#5cd4c4',
				danger: '#f0918a'
			}
		}
	},
	plugins: []
};
