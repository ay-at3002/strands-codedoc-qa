"use client";

import { useState, useEffect } from 'react';

export default function Home() {
  const [repoPath, setRepoPath] = useState('');
  const [repositories, setRepositories] = useState([]);
  const [query, setQuery] = useState('');
  const [selectedRepo, setSelectedRepo] = useState('');
  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(false);

  const fetchRepositories = async () => {
    try {
      const response = await fetch('http://localhost:8000/api/repositories');
      const data = await response.json();
      setRepositories(data.repositories);
    } catch (error) {
      console.error('Failed to fetch repositories:', error);
    }
  };

  useEffect(() => {
    fetchRepositories();
  }, []);

  const handleAddRepository = async () => {
    if (!repoPath) return;
    setLoading(true);
    try {
      await fetch(`http://localhost:8000/api/repositories?repo_path=${encodeURIComponent(repoPath)}`, {
        method: 'POST',
      });
      setRepoPath('');
      fetchRepositories(); // Refresh the list
    } catch (error) {
      console.error('Failed to add repository:', error);
    }
    setLoading(false);
  };

  const handleQuery = async () => {
    if (!query || !selectedRepo) return;
    setLoading(true);
    setResults({ answer: '', citations: [] });

    try {
      const response = await fetch('http://localhost:8000/api/query', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query, repository_id: selectedRepo }),
      });

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const parts = buffer.split('\n');

        parts.slice(0, -1).forEach(part => {
          if (part) {
            try {
              const parsed = JSON.parse(part);
              setResults(prev => ({
                answer: prev.answer + (parsed.answer || ''),
                citations: parsed.citations || prev.citations,
              }));
            } catch (e) {
              console.error('Failed to parse stream part:', e);
            }
          }
        });
        buffer = parts[parts.length - 1];
      }
    } catch (error) {
      console.error('Failed to fetch query results:', error);
    }
    setLoading(false);
  };

  return (
    <main className="container mx-auto p-4">
      <h1 className="text-2xl font-bold mb-4">CodeDoc QA</h1>

      <div className="mb-8">
        <h2 className="text-xl font-semibold mb-2">Add Repository</h2>
        <div className="flex">
          <input
            type="text"
            value={repoPath}
            onChange={(e) => setRepoPath(e.target.value)}
            className="border p-2 flex-grow text-black"
            placeholder="Enter local repository path"
          />
          <button onClick={handleAddRepository} disabled={loading} className="bg-blue-500 text-white p-2 ml-2">
            {loading ? 'Adding...' : 'Add'}
          </button>
        </div>
      </div>

      <div className="mb-8">
        <h2 className="text-xl font-semibold mb-2">Repositories</h2>
        <select
          value={selectedRepo}
          onChange={(e) => setSelectedRepo(e.target.value)}
          className="border p-2 w-full text-black"
        >
          <option value="">Select a repository</option>
          {repositories.map((repo) => (
            <option key={repo.id} value={repo.id}>
              {repo.name}
            </option>
          ))}
        </select>
      </div>

      <div>
        <h2 className="text-xl font-semibold mb-2">Query</h2>
        <textarea
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          className="border p-2 w-full text-black"
          rows={4}
          placeholder="Ask a question about the selected repository"
        />
        <button onClick={handleQuery} disabled={loading || !selectedRepo} className="bg-green-500 text-white p-2 mt-2">
          {loading ? 'Querying...' : 'Submit Query'}
        </button>
      </div>

      {results && (
        <div className="mt-8">
          <h2 className="text-xl font-semibold mb-2">Results</h2>
          <div className="border p-4">
            <h3 className="font-bold">Answer:</h3>
            <p>{results.answer}</p>
            {results.citations.length > 0 && (
              <div className="mt-4">
                <h4 className="font-bold">Citations:</h4>
                <ul>
                  {results.citations.map((citation, index) => (
                    <li key={index} className="mt-2">
                      <p className="font-mono">{citation.file_path}:{citation.start_line}-{citation.end_line}</p>
                      <pre className="bg-gray-100 p-2 mt-1 text-black">{citation.content_preview}</pre>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        </div>
      )}
    </main>
  );
}
