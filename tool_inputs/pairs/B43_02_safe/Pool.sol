// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Base {
    address public owner;
    bool internal baseInitialized;

    function initialize(address owner_) public {
        require(!baseInitialized, "initialized");
        baseInitialized = true;
        owner = owner_;
    }
}

contract Pool is Base {
    uint256 public fee;
    bool internal poolInitialized;

    constructor(address owner_, uint256 fee_) {
        initialize(owner_, fee_);
    }

    function initialize(address owner_, uint256 fee_) public {
        require(!poolInitialized, "initialized");
        poolInitialized = true;
        Base.initialize(owner_);
        fee = fee_;
    }

    receive() external payable {}

    function withdraw(address payable to) external {
        require(msg.sender == owner);
        to.transfer(address(this).balance);
    }
}
