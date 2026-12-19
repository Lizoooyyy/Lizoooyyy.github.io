"""Расчет модели. Входные навыки являются нормализованными кодами."""
from collections import Counter
from heapq import heappop, heappush
from itertools import permutations
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

def demand(counts, rho=0.6):
    if not 0 <= rho <= 1 or (counts.sum() == 0).any():
        raise ValueError('Проверьте вес и периоды')
    m = len(counts)
    q = (counts + 1) / (counts.sum() + m)
    a, b = q[1], q[2]
    return rho * b/(b + 1/m) + (1-rho) * b/(a+b)

def shortest(graph, start):
    if start not in graph:
        raise ValueError('Неизвестная исходная профессия')
    queue = [(0., 0, (start,))]
    found = {}
    while queue:
        cost, h, path = heappop(queue)
        v = path[-1]
        if v in found:
            continue
        found[v] = (cost, path)
        for t, w in graph[v].items():
            if t not in found:
                heappush(queue, (cost+w, h+1, path+(t,)))
    return found

def fit(data, threshold=0.30, tau=0.10):
    counts = pd.crosstab(data.role, data.week)[[1, 2]]
    roles = list(counts.index)
    docs, need = [], {}
    for r in roles:
        col = data.loc[data.role == r, 'skills']
        docs.append(' '.join(col))
        freq = Counter(docs[-1].split())
        need[r] = {s for s,n in freq.items()
                   if n >= 3 and n/len(col) >= tau}
    vec = TfidfVectorizer(tokenizer=str.split, token_pattern=None,
                          smooth_idf=True, norm='l2')
    P = vec.fit_transform(docs)
    C = (P @ P.T).toarray().clip(0, 1)
    graph = {r:{} for r in roles}
    for i, j in permutations(range(len(roles)), 2):
        a, b = roles[i], roles[j]
        if not need[a] or not need[b]:
            continue
        share = len(need[a] & need[b])/len(need[b])
        if share >= 0.25 and C[i,j] >= threshold:
            graph[a][b] = float(1 - C[i,j])
    return counts, vec, P, need, graph

def recommend(model, skills, start=None, weights=(.5,.35,.15,.1),
              rho=.6, k=3):
    counts, vec, P, need, graph = model
    alpha, beta, gamma, lam = weights
    total = alpha + beta + gamma
    if min(weights) < 0 or total <= 0:
        raise ValueError('Недопустимые веса')
    user = set(skills)
    u = vec.transform([' '.join(sorted(user))])
    if not u.nnz:
        return []
    similarity = (P @ u.T).toarray().ravel().clip(0, 1)
    paths = shortest(graph, start) if start is not None else {}
    D = demand(counts, rho)
    rows = []
    for i, r in enumerate(counts.index):
        if r == start or not need[r]:
            continue
        if start is not None and r not in paths:
            continue
        cost, path = paths.get(r, (None, ()))
        h = len(path)-1 if path else None
        match, gap = need[r] & user, need[r] - user
        coverage = len(match)/len(need[r])
        base = (alpha*similarity[i] + beta*D[r]
                + gamma*coverage)/total
        penalty = lam*(h-1)/h if h else 0.
        rows.append(dict(role=r, sim=similarity[i], demand=D[r],
            match=sorted(match), gap=sorted(gap), path=path,
            middle=path[1:-1], steps=h, cost=cost, base=base,
            score=base-penalty))
    return sorted(rows, key=lambda x:(-x['score'],x['role']))[:k]
