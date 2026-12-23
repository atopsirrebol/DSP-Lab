#pragma once
#include <atomic>
#include <array>
#include <cstddef>
namespace aec {
// Exactly one producer and one consumer. The owner never overwrites unread data.
template<class T,std::size_t Capacity> class Ring {
    static_assert(Capacity>1 && (Capacity&(Capacity-1))==0);
    static_assert(std::atomic<std::size_t>::is_always_lock_free);
    alignas(64) std::atomic<std::size_t> head{0};
    alignas(64) std::atomic<std::size_t> tail{0};
    alignas(64) std::array<T,Capacity> slots{};
public:
    bool try_push(const T& value){
        auto h=head.load(std::memory_order_relaxed);
        if(h-tail.load(std::memory_order_acquire)==Capacity)return false;
        slots[h&(Capacity-1)]=value;
        head.store(h+1,std::memory_order_release);return true;
    }
    bool try_pop(T& out){
        auto t=tail.load(std::memory_order_relaxed);
        if(t==head.load(std::memory_order_acquire))return false;
        out=slots[t&(Capacity-1)];
        tail.store(t+1,std::memory_order_release);return true;
    }
};
}