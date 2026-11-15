import adapter from '@sveltejs/adapter-static';
import { sveltekit } from '@sveltejs/kit/vite';
import { defineConfig, loadEnv } from 'vite';

export default defineConfig(({ mode }) => ({
    plugins: [
        sveltekit({
            paths: { base: (loadEnv(mode, '.', 'BASE_PATH').BASE_PATH ?? '') as '' | `/${string}` },
            compilerOptions: {
                // Force runes mode for the project, except for libraries
                runes: ({ filename }) =>
                    filename.split(/[/\\]/).includes('node_modules')
                        ? undefined
                        : true
            },

            adapter: adapter({
                pages: 'build',
                assets: 'build'
            })
        })
    ]
}));
