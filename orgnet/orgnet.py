import networkx as nx
import itertools as it

class Person:
    """A member of the organization"""
    def __init__(self, name):
        self.name = str(name)

    def get_name(self):
        return(self.name)

def make_Triangle(three_Persons, G = nx.Graph()):
    assert(len(three_Persons)==3)
    G.add_nodes_from(three_Persons)
    G.add_edges_from(it.permutations(three_Persons, 2))
    return(G)

#Each triangle needs to contain its own annotation -- 'function'. Implement org as network of networks? but nodes need to be common across subgraphs.
