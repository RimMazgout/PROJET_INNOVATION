// ESLint configuration for the React/TypeScript frontend.
// Uses the flat-config-compatible legacy format (.cjs) for ESLint 8.x.
// Will be verified by running `npm run lint` once npm is available (Phase 4).
module.exports = {
  root: true,
  env: {
    browser: true,
    es2020: true,
  },
  extends: [
    'eslint:recommended',
    'plugin:@typescript-eslint/recommended',
    'plugin:react-hooks/recommended',
  ],
  ignorePatterns: ['dist', 'build', '.eslintrc.cjs'],
  parser: '@typescript-eslint/parser',
  parserOptions: {
    ecmaVersion: 'latest',
    sourceType: 'module',
  },
  plugins: ['react-refresh', '@typescript-eslint'],
  rules: {
    // Warn on components that cannot be safely fast-refreshed by Vite
    'react-refresh/only-export-components': [
      'warn',
      { allowConstantExport: true },
    ],
    // Disallow explicit `any` — reduces type-safety issues
    '@typescript-eslint/no-explicit-any': 'warn',
    // Unused variables are errors (consistent with tsconfig strict mode)
    '@typescript-eslint/no-unused-vars': ['error', { argsIgnorePattern: '^_' }],
  },
}
