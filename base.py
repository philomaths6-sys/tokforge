"""
Implementing the base Tokenizer class and few helper functions.
"""

import unicodedata

def get_stats(ids, counts=None):
    """ 
    given list of itengers , return a dict of counts of consecutive pairs.
    Optinally allows to update an existing dictionary of counts.
    """
    counts = {} if counts is None else counts
    for pair in zip(ids, ids[1:]):
        counts[pair] = counts.get(pair, 0) + 1
    return counts


def merge(ids, pair, idx):
    """
    In the list of integers (ids) , replace all consecutive occurrences
    of pair with new integer token idx
    """
    newids = []
    i=0
    while i < len(ids):
        if ids[i] == pair[0] and i < len(ids)-1 and ids[i+1] == pair[1]:
            newids.append(idx)
            i+=2
        else:
            newids.append(ids[i])
            i +=1

    return newids



# display transformation
def replace_control_characters(s:str) -> str:
    # we dont want to print control charcters
    # which distort the output(e.g. \n or much worse)
    chars = []
    for ch in s:
        if unicodedata.category(ch)[0]!= "C":
            chars.append(ch) # this char is ok
        else:
            chars.append(f"\\u{ord(ch):04x}") # escape
    return "".join(chars)



def render_token(t: bytes) -> str:
    s = t.decode('utf-8', errors='replace')
    s = replace_control_characters(s)
    return s


# the base class Tokenizer 


class Tokenizer:

    def __init__(self):
        self.merges = {} # (int ,int) -> int
        self.pattern = "" # str
        self.special_tokens = {} # str -> int eg. {'<|endoftext|>': 10000}
        self.vocab = self._build_vocab() # int -> bytes


    def train(self, text, vocab_size, verbose=False):
        # tokenizer can train a vocablary of size vocab_size from text
        raise NotImplementedError

    def encode(self, tetx):
        raise NotImplementedError

    def decode(self, text):
        raise NotImplementedError

    def _build_vocab(self):
        vocab = {idx : bytes([idx]) for idx in range(256)}

        for(p0, p1) , idx in self.merges.items():
            vocab[idx] = vocab[p0] + vocab[p1]
        for special , idx in self.special_tokens.items():
            vocab[idx] = special.encode("utf-8")
        return vocab



    def save(self, file_prefix):
        """
        Saves two files: file_prefix.vocab and file_prefix.model
        - model file is critical one, intended for load()
        - vocab file is just a pretty printed version for human inspection only
        """

        model_file = file_prefix + ".model"
        with open(model_file, 'w') as f:

            f.write("tokforge v1\n")
            f.write(f"{self.pattern}\n")

            f.write(f"{len(self.special_tokens)}\n")

            for special, idx in self.special_tokens.items():
                f.write(f"{special} {idx}\n")

            for idx1, idx2 in self.merges:
                f.write(f"{idx1} {idx2}\n")

        # write the vocab: for the human to look at
        vocab_file = file_prefix + ".vocab"
        inverted_merges = {idx:pair for pair, idx in self.merges.items()}
        with open(vocab_file, "w", encoding="utf-8") as f:
            for idx , token in self.vocab.items():
                # note: many tokens may be partial utf-8 sequences
                # and cannot be decoded into valid strings. Here we're using
                # errors = 'replace' to replace them with the replacemnt char
                # this also mean we cannot possibly use .vocab in load()

                s = render_token(token)

                if idx in inverted_merges:
                    # if this token has children, render it nicely as a merge
                    idx0, idx1 = inverted_merges[idx]
                    s0 = render_token(self.vocab[idx0])
                    s1 = render_token(self.vocab[idx1])
                    f.write(f"[{s0}][{s1}] -> [{s}] {idx}\n")
                else:
                    f.write(f"[{s}] {idx}\n")


    def load(self, model_file):
        """ Inverse of save() but only for the model file"""
        assert model_file.endwith(".model")

        merges = {}
        special_tokens = {}
        idx = 256
        with open(model_file, 'r', encoding="utf-8") as f:
            version = f.readline().strip()

            assert version == "tokforge v1"

            self.pattern = f.readline().strip()

            num_special = int(f.readline().strip())
            for _ in range(num_special):
                special, special_idx = f.readline().strip().split()
                special_tokens[special] = int(special_idx)

            for line in f:
                idx1, idx2 = map(int, line.split())
                merges[(idx1,idx2)] = idx
                idx += 1

            self.merges = merges
            self.special_tokens = special_tokens
            self.vocab = self._build_vocab()


    
