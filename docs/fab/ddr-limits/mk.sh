mk () 
{ 
    rm -rf w/$1;
    mkdir -p w/$1/hardware;
    cp -r a/rea w/$1/;
    for f in a/hardware/*;
    do
        ln -sfn $PWD/$f w/$1/hardware/$(basename $f);
    done;
    rm w/$1/hardware/tau-zero-rpi-clone.*;
    cp a/hardware/tau-zero-rpi-clone.* w/$1/hardware/
}
