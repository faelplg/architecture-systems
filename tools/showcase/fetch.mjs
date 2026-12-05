/** Fetch a product repository at its pinned commit into a fresh ignored directory.
 * Shallow, blob-less fetch of exactly that SHA; no cache, no fallback copy.
 */
import { mkdirSync, rmSync } from 'node:fs';
import { spawnSync } from 'node:child_process';

export const SHA = /^[0-9a-f]{40}$/;

function git(cwd, args) {
  const result = spawnSync('git', args, { cwd, encoding: 'utf8' });
  if (result.error) throw result.error;
  if (result.status !== 0) {
    throw new Error(`git ${args.join(' ')} failed (${result.status}): ${result.stderr.trim()}`);
  }
  return result.stdout.trim();
}

export function remoteUrl(repo) {
  if (!/^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/.test(repo)) throw new Error(`Invalid repository "${repo}"`);
  return `https://github.com/${repo}.git`;
}

export function fetchProduct(product, directory) {
  if (!SHA.test(product.ref ?? '')) {
    throw new Error(`${product.id}: ref must be a full 40-character lowercase commit SHA, got "${product.ref}"`);
  }
  rmSync(directory, { recursive: true, force: true });
  mkdirSync(directory, { recursive: true });
  git(directory, ['init', '--quiet']);
  git(directory, ['remote', 'add', 'origin', remoteUrl(product.repo)]);
  try {
    git(directory, ['-c', 'protocol.version=2', 'fetch', '--quiet', '--depth', '1',
      '--filter=blob:none', 'origin', product.ref]);
  } catch (error) {
    throw new Error(`${product.id}: could not fetch ${product.repo} at ${product.ref}. ${error.message}`);
  }
  git(directory, ['-c', 'advice.detachedHead=false', 'checkout', '--quiet', '--detach', 'FETCH_HEAD']);
  const head = git(directory, ['rev-parse', 'HEAD']);
  if (head !== product.ref) {
    throw new Error(`${product.id}: fetched HEAD ${head} does not equal pinned ref ${product.ref}`);
  }
  return head;
}
