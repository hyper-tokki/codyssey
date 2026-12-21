import { useCallback, useEffect, useState } from 'react';

/**
 * GitHub 공개 저장소 목록을 불러오는 커스텀 훅.
 * @param {string} username GitHub 아이디
 * @returns {{ data: Array, loading: boolean, error: string|null, refetch: () => void }}
 */
export function useGitHubRepos(username) {
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [reloadCount, setReloadCount] = useState(0);

  // 다시 시도 버튼이 호출한다. 카운터를 올려 useEffect를 재실행시킨다.
  const refetch = useCallback(() => {
    setReloadCount((count) => count + 1);
  }, []);

  useEffect(() => {
    const controller = new AbortController();

    async function loadRepos() {
      setLoading(true);
      setError(null);
      try {
        const response = await fetch(
          `https://api.github.com/users/${username}/repos?sort=updated&per_page=100`,
          { signal: controller.signal },
        );
        if (!response.ok) {
          if (response.status === 403) {
            throw new Error(
              'GitHub API 요청 한도를 초과했어요(403). 잠시 뒤에 다시 시도해 주세요.',
            );
          }
          if (response.status === 404) {
            throw new Error(`GitHub 사용자 ${username}를 찾을 수 없어요(404).`);
          }
          throw new Error(`저장소를 불러오지 못했어요(HTTP ${response.status}).`);
        }
        const repos = await response.json();
        setData(Array.isArray(repos) ? repos : []);
      } catch (err) {
        if (err.name === 'AbortError') return; // 언마운트/재요청 시 중단된 요청은 무시
        setError(err.message || '알 수 없는 오류가 발생했어요.');
        setData([]);
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    }

    loadRepos();
    // cleanup: 컴포넌트가 사라지거나 username이 바뀌면 진행 중 요청을 취소한다.
    return () => controller.abort();
  }, [username, reloadCount]);

  return { data, loading, error, refetch };
}
