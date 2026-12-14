import numpy as np

def fast_matching(int[:] TM_sort, int ports, int asic, int port_per_asic):

    cdef int[:] outport = np.zeros(asic,np.int32)
    cdef int[:] inport = np.zeros(ports,np.int32)
    cdef int[:] matching = np.zeros(ports,np.int32)
    cdef int N = TM_sort.shape[0]
    cdef int ind_port
    cdef int ind_asic

    for i in range(N):
        ind_port = TM_sort[i]//asic
        ind_asic = TM_sort[i]%asic

        if inport[ind_port] == 0:
            if outport[ind_asic] < port_per_asic:
                inport[ind_port] = 1
                outport[ind_asic] += 1
                matching[ind_port] = ind_asic
    return matching