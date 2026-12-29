import struct
def tfs(b,stamp=False):
    o=4; n=struct.unpack_from('<I',b,o)[0]; o+=4
    def al(o,k): return 4+((o-4+k-1)//k)*k
    for _ in range(n):
        o=al(o,4); z=struct.unpack_from('<iI',b,o); o+=8; r=[]
        for _ in range(2):
            o=al(o,4); l=struct.unpack_from('<I',b,o)[0]; o+=4; r.append(b[o:o+l-1].decode()); o+=l
        o=al(o,8); v=struct.unpack_from('<7d',b,o); o+=56; yield (z[0]+z[1]*1e-9) if stamp else (r[0],r[1],v)
