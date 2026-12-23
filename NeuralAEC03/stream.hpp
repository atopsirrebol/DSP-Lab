// PyTorch packed rows: GRU r,z,n / LSTM i,f,g,o. One instance per stream.
struct Net {
    bool forget = getenv("AEC_RESET_EACH_FRAME")!=nullptr;
    string type;
    int a,h,g;
    V wi,wh,bi,bh,state,cell;
    Layer in{0,0},out{0,0};
    void load(string path){
        ifstream f(path);
        f>>type;
        if(type!="mlp" && type!="gru" && type!="lstm")throw runtime_error("unknown model");
        a=type=="mlp"?48:32;
        h=type=="mlp"?32:type=="gru"?20:16;
        g=type=="mlp"?1:type=="gru"?3:4;
        in=Layer(I,a);out=Layer(h,18);
        in.read(f);
        auto read=[&](V& v,int n){v.resize(n);for(double& x:v)f>>x;};
        read(wi,h*g*a);
        if(g>1)read(wh,h*g*h);
        read(bi,h*g);
        if(g>1)read(bh,h*g);
        out.read(f);
        reset();
    }
    void reset(){state.assign(h,0);cell.assign(h,0);}
    static double sig(double x){return 1/(1+exp(-x));}
    V infer(const Row& row){
        if(forget)reset();
        V x=in.apply(V(row.begin(),row.end()));
        double u[64],v[64]={};
        // Finish every recurrent product before writing the next state.
        for(int i=0;i<h*g;i++){
            u[i]=bi[i];
            for(int j=0;j<a;j++)u[i]+=wi[i*a+j]*x[j];
            if(g==1)continue;
            v[i]=bh[i];
            for(int j=0;j<h;j++)v[i]+=wh[i*h+j]*state[j];
        }
        for(int j=0;j<h;j++){
            auto pre=[&](int k){return u[k*h+j]+v[k*h+j];};
            if(g==1)state[j]=max(0.,u[j]);
            else if(g==3){
                double r=sig(pre(0)),z=sig(pre(1));
                double n=tanh(u[2*h+j]+r*v[2*h+j]);
                state[j]=z*state[j]+(1-z)*n;
            }else{
                cell[j]=sig(pre(1))*cell[j]+sig(pre(0))*tanh(pre(2));
                state[j]=sig(pre(3))*tanh(cell[j]);
            }
        }
        return out.apply(state,true);
    }
};