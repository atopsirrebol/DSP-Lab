// Reuse the original feature extraction, MDF and synthesis path.
#define TEMPORAL_AEC
#include "../AEC07/hybrid.cpp"
#include <chrono>
int main(int argc,char**argv){
    if(argc==3)return temporal_pipeline(argc,argv);
    if(argc!=4)return 1;
    Net net;net.load(argv[2]);
    ifstream in(argv[1],ios::binary);
    ofstream out(argv[3],ios::binary);
    vector<Row> rows;
    array<double,117> data;
    while(in.read((char*)data.data(),sizeof data)){
        Row r;copy_n(data.begin(),I,r.begin());rows.push_back(r);
        V y=net.infer(r);out.write((char*)y.data(),18*sizeof(double));
    }
    if(!out || rows.empty())return 2;
    using Clock=chrono::steady_clock;
    volatile double sum=0;
    for(int run=0;run<11;run++){
        net.reset();
        auto start=Clock::now();
        for(auto& x:rows)sum+=net.infer(x)[0];
        auto us=chrono::duration<double,micro>(Clock::now()-start).count()/rows.size();
        cout<<us<<"\n";
    }
    return isfinite(sum)?0:3;
}