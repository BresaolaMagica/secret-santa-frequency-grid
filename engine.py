import math
import random

class Engine: 
	
	# Intuition Degree parameters
	GI_cap = 0.3
	gamma = 3
	
	# General constraints
	min_L = 3
	min_prtcp = 3
	
	max_attempts = 100000
	
	def __init__(self, names_list: list[str], L: int, seed: int | None = None):
		"""
		Initializes the engine with grid size L, participant tokens, and an optional PRNG seed.
		"""
		if seed is not None:
			random.seed(seed)
		
		if L < Engine.min_L:
			raise ValueError(f"[ERR 003] Grid size L must be at least {Engine.min_L}.")
		self.L = L
		
		self.giver_list = self._names_2_tokens(names_list)
		
		if len(self.giver_list) < Engine.min_prtcp:
			raise ValueError(f"[ERR 004] Participant list is too short (len = {len(self.giver_list)}, min = {Engine.min_prtcp}).")
			
		self.dict_token_2_name = {
			token : name.strip().capitalize()
			for token, name in zip(self.giver_list, names_list)
		}
	
	@staticmethod
	def _names_2_tokens(names_list: list[str]) -> list[str]:
		"""
		Converts a list of names into unique 2-character tokens (last + first letter).
		"""
		tokens_list = []
		tokens_set = set()
		
		for raw_name in names_list:
			
			name = raw_name.strip().upper()
			
			if len(name) < 2:
				raise ValueError(f"[ERR 001] Name <{name}> is too short (minimum 2 characters).")
			
			token = name[-1] + name[0]
			
			if token in tokens_set:
				raise ValueError(f"[ERR 002] Duplicate token ({token}) generated from name ({name}).")
			
			tokens_list.append(token)
			tokens_set.add(token)
		
		return tokens_list
	
	@staticmethod
	def _get_perm(input_list: list) -> list:
		"""
		Returns a random permutation of input_list.
		"""
		dummy_list = input_list.copy()
		output_list = []
		
		while len(dummy_list) > 0:
			idx = random.randrange(len(dummy_list))
			item = dummy_list.pop(idx)
			output_list.append(item)
			
		return output_list
	
	@staticmethod
	def _get_derangement(input_list: list) -> list:
		"""
		Generates a derangement of input_list via rejection sampling.
		"""
		if len(input_list) < 2:
			raise ValueError("[ERR 005] Cannot generate a derangement for a list with fewer than 2 elements.")
		
		while True:
			test_pass = True
			perm = Engine._get_perm(input_list)
			
			for i in range(len(perm)):
				if input_list[i] == perm[i]:
					test_pass = False
					break
			
			if test_pass:
				break
			
		return perm
	
	@staticmethod
	def max_idx_val(input_list: list[int]) -> tuple[int, int]:
		"""
		Returns (index, value) of the first maximum element in input_list.
		"""
		max_val = input_list[0]
		max_idx = 0
		
		for idx, val in enumerate(input_list):
			if val > max_val:
				max_val = val
				max_idx = idx
				
		output = (max_idx, max_val)
		
		return output
	
	def _get_GI(self, input_grid: list[str]) -> float:
		"""
		Computes the raw Intuition Degree (GI) for a grid, excluding the giver's zero count.
		"""
		m = len(self.giver_list) - 1
		
		freq = self._grid_count(input_grid)
		freq.remove(0)
		
		sum_i = 0
		
		for n_i in freq:
			x_i = n_i / len(input_grid)
			sum_i += (abs(x_i - 1/m)) ** self.gamma
			
		output = (sum_i / m) ** (1/self.gamma)
		
		return output
		
	def _get_norm_GI(self, input_grid: list[str]) -> float:
		"""
		Computes the normalized Intuition Degree in [0, 1] for a grid.
		"""
		m = len(self.giver_list) - 1
		GI = self._get_GI(input_grid)
		
		GI_max = ( (1/m) * ( (1 - 1/m)**(self.gamma) + (m - 1) * (1/m)**(self.gamma) ) )**(1/self.gamma)
		GI_norm = GI / GI_max
		
		return GI_norm
				
	def create_grid(self, giver_token: str, receiver_token: str) -> list[str]:
		"""
		Generates a valid grid encoding receiver_token for giver_token.
		"""		
		for _ in range(self.max_attempts):
			
			grid = self._random_grid(giver_token)
			
			test1 = self._test1_check_winner(grid, receiver_token)
			test2 = self._test2_check_GI(grid)
			
			if test1 and test2:
				return grid
				
		raise RuntimeError(
			f"[ERR 007] Unable to generate a valid grid within {self.max_attempts} attempts. "
			"Try increasing GI_cap."
		)
		
	def _grid_count(self, grid: list[str]) -> list[int]:
		"""
		Returns token occurrence counts ordered according to self.giver_list.
		"""
		output = []
		for token in self.giver_list:
			output.append(grid.count(token))
		return output
			
	def _random_grid(self, giver_token: str) -> list[str]:
		"""
		Generates a random L^2 token sequence excluding giver_token.
		"""
		
		available_tokens = [t for t in self.giver_list if t != giver_token]
		output = []
		
		for _ in range(self.L**2):
			output.append(random.choice(available_tokens))
			
		return output
	
	def _test1_check_winner(self, grid: list[str], receiver_token: str) -> bool:
		"""
		Checks that receiver_token is the unique strict mode of the grid.
		"""
		freq = self._grid_count(grid)
		max_idx, max_val = Engine.max_idx_val(freq)
		
		if freq.count(max_val) != 1:
			return False
		
		if max_idx != self.giver_list.index(receiver_token):
			return False
		
		return True
	
	def _test2_check_GI(self, grid: list[str]) -> bool:
		"""
		Checks that the grid's normalized Intuition Degree does not exceed GI_cap.
		"""
		return self._get_norm_GI(grid) <= Engine.GI_cap
	
	def run_pipeline(self) -> dict[str, list[str]]:
		"""
		Pairs givers and receivers via a derangement and builds a grid for each giver.
		"""
		
		receiver_list = Engine._get_derangement(self.giver_list)
		
		output_dict = {}
		
		for giver, receiver in zip(self.giver_list, receiver_list):
			output_dict[giver] = self.create_grid(giver, receiver)
			
		return output_dict
	
	@staticmethod
	def print_grid(grid: list[str]):
		"""
		Prints a flat grid list formatted as an L x L matrix.
		"""
		n = len(grid)
		L = math.isqrt(n)
		
		if L ** 2 != n or n == 0:
			raise ValueError(f"[ERR 006] Grid length ({n}) is not a valid non-zero perfect square.")
			
		for i in range(0, n, L):
			print(" ".join(grid[i : i + L]))
		
	def print_output(self, output_dict: dict[str, list[str]]):
		"""
		Prints each participant's name followed by their assigned grid.
		"""
		for giver, receiver_grid in output_dict.items():
			print(self.dict_token_2_name[giver])
			Engine.print_grid(receiver_grid)
			print()
