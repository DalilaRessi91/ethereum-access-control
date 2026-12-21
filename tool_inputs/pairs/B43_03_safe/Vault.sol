// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Base {
    address public owner;
    bool internal initialized;

    function initialize(address owner_) public virtual {
        require(!initialized, "initialized");
        initialized = true;
        owner = owner_;
    }
}

contract Vault is Base {
    constructor(address owner_) {
        initialize(owner_);
    }

    function initialize(address owner_) public override {
        super.initialize(owner_);
    }

    receive() external payable {}

    function withdraw(address payable to) external {
        require(msg.sender == owner);
        to.transfer(address(this).balance);
    }
}
