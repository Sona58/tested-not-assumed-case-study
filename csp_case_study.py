import numpy as np, itertools, random
from corpus import build_transition_matrix

vocab = ['Dha', 'Dhin', 'Na', 'Tin', '-']
M = len(vocab)
T, counts, total = build_transition_matrix(vocab)
idx = {b: i for i, b in enumerate(vocab)}

def is_valid(bols, required_end='Dha'):
	if bols[-1] != required_end: return False
	for i in range(len(bols)-1):
		if bols[i]==bols[i+1]: return False
		if T[idx[bols[i]], idx[bols[i+1]]] > 0: return False
	return True
	
d = 5
N = M**d
K = 0
for combo in itertools.product(vocab, repeat=d):
	if is_valid(list(combo)):
		K += 1
print('d=', d, 'N=', N, 'K=', K, 'pct=', 100*K/N)

# Grover iterations
n_iter = round((np.pi/4)*np.sqrt(N/K))
print('Grover iterations:', n_iter)
print('classical expected calls:', N/K)

# backtracking randomized-order mean
def backtracking_calls(d, seed):
	rng = random.Random(seed)
	calls = [0]
	def valid_next(prev, nxt):
		calls[0]+=1
		if prev is not None and prev==nxt: return False
		if prev is not None and T[idx[prev], idx[nxt]]>0: return False
		return True
	def dfs(pos, prev, phrase):
		syms = vocab[:]
		rng.shuffle(syms)
		if pos==d:
			return phrase if phrase[-1]=='Dha' else None
		for sym in syms:
			if valid_next(prev, sym):
				r = dfs(pos+1, sym, phrase+[sym])
				if r is not None: return r
		return None
	sol = dfs(0, None, [])
	return calls[0]
	
calls_list = [backtracking_calls(d, s) for s in range(50)]
print('backtracking mean calls:', np.mean(calls_list), 'range', min(calls_list), max(calls_list))
print('Grover normalized cost (iterations * d):', n_iter*d)